#!/usr/bin/env python3
"""Generate the level-2 Fullercode triangles as an OGC GeoPackage.

The script deliberately uses only the Python standard library.  It reads the
icosahedron used by ``fullercode-ts``, reproduces its 16-way subdivision, and
writes EPSG:4326 geometries that QGIS can reproject on the fly.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


Vector3 = tuple[float, float, float]
LonLat = tuple[float, float]

DEFAULT_ICOSAHEDRON = (
    Path(__file__).resolve().parent.parent / "fullercode-ts" / "icosahedron.json"
)
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "fullercode_level2.gpkg"

WGS84_WKT = (
    'GEOGCS["WGS 84",DATUM["WGS_1984",'
    'SPHEROID["WGS 84",6378137,298.257223563]],'
    'PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],'
    'AXIS["Latitude",NORTH],AXIS["Longitude",EAST],'
    'AUTHORITY["EPSG","4326"]]'
)


@dataclass(frozen=True)
class Triangle:
    code: str
    face_code: str
    sub_code: str
    orientation: str
    corners: tuple[Vector3, Vector3, Vector3]
    ring: tuple[LonLat, ...]
    label_point: LonLat
    pole_vertex: bool
    contains_pole: bool
    crosses_antimeridian: bool

    @property
    def is_polar(self) -> bool:
        return self.pole_vertex or self.contains_pole


def normalize(vector: Sequence[float]) -> Vector3:
    length = math.sqrt(sum(component * component for component in vector))
    if length == 0.0:
        raise ValueError("Cannot normalize the null vector")
    return tuple(component / length for component in vector)  # type: ignore[return-value]


def midpoint(a: Vector3, b: Vector3) -> Vector3:
    """Return the great-circle midpoint, as in Subtriangles.ts."""
    return normalize((a[0] + b[0], a[1] + b[1], a[2] + b[2]))


def slerp(a: Vector3, b: Vector3, fraction: float) -> Vector3:
    """Interpolate at constant angular distance along the shortest great circle."""
    dot = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))
    angle = math.acos(dot)
    if angle < 1e-15:
        return a
    sin_angle = math.sin(angle)
    weight_a = math.sin((1.0 - fraction) * angle) / sin_angle
    weight_b = math.sin(fraction * angle) / sin_angle
    return normalize(tuple(weight_a * x + weight_b * y for x, y in zip(a, b)))


def to_lon_lat(vector: Vector3) -> LonLat:
    x, y, z = normalize(vector)
    longitude = math.degrees(math.atan2(y, x))
    latitude = math.degrees(math.asin(max(-1.0, min(1.0, z))))
    return longitude, latitude


def subdivide(corners: tuple[Vector3, Vector3, Vector3]) -> list[tuple[Vector3, Vector3, Vector3]]:
    """Reproduce the 16 sub-face definitions from fullercode-ts/Subtriangles.ts."""
    a, b, c = corners
    ab = midpoint(a, b)
    bc = midpoint(b, c)
    ac = midpoint(a, c)

    ac_ab = midpoint(ac, ab)
    ab_bc = midpoint(ab, bc)
    bc_ac = midpoint(bc, ac)

    a_ab = midpoint(a, ab)
    ab_b = midpoint(ab, b)
    b_bc = midpoint(b, bc)
    bc_c = midpoint(bc, c)
    c_ac = midpoint(c, ac)
    ac_a = midpoint(ac, a)

    return [
        (ac_ab, ab_bc, bc_ac),
        (a, a_ab, ac_a),
        (ac_ab, ac_a, a_ab),
        (a_ab, ab, ac_ab),
        (ab_bc, ac_ab, ab),
        (ab, ab_b, ab_bc),
        (ab_b, b, b_bc),
        (b_bc, ab_bc, ab_b),
        (ab_bc, b_bc, bc),
        (bc, bc_ac, ab_bc),
        (bc_ac, bc, bc_c),
        (c_ac, bc_c, c),
        (bc_c, c_ac, bc_ac),
        (ac, bc_ac, c_ac),
        (bc_ac, ac, ac_ab),
        (ac_a, ac_ab, ac),
    ]


def densified_ring(
    corners: tuple[Vector3, Vector3, Vector3], segments_per_side: int
) -> tuple[LonLat, ...]:
    """Create a closed ring with exactly N great-circle segments on each side."""
    points: list[LonLat] = []
    for start, end in zip(corners, (corners[1], corners[2], corners[0])):
        # The endpoint is the first point of the following side.  Omitting it
        # here prevents duplicate corner coordinates in the ring.
        for segment in range(segments_per_side):
            points.append(to_lon_lat(slerp(start, end, segment / segments_per_side)))
    points.append(points[0])
    return tuple(points)


def crosses_antimeridian(ring: Sequence[LonLat]) -> bool:
    """Return true when a densified ring segment crosses longitude +/-180."""
    return any(abs(b[0] - a[0]) > 180.0 for a, b in zip(ring, ring[1:]))


def contains_direction(
    corners: tuple[Vector3, Vector3, Vector3], direction: Vector3
) -> bool:
    """Test whether a direction is inside a convex minor-arc spherical triangle."""
    edge_sides: list[float] = []
    for start, end in zip(corners, (corners[1], corners[2], corners[0])):
        normal = (
            start[1] * end[2] - start[2] * end[1],
            start[2] * end[0] - start[0] * end[2],
            start[0] * end[1] - start[1] * end[0],
        )
        edge_sides.append(sum(a * b for a, b in zip(normal, direction)))
    tolerance = 1e-12
    return all(side >= -tolerance for side in edge_sides) or all(
        side <= tolerance for side in edge_sides
    )


def make_triangles(
    icosahedron_path: Path,
    segments_per_side: int = 4,
    pole_latitude: float = 85.0,
) -> list[Triangle]:
    if segments_per_side < 1:
        raise ValueError("segments_per_side must be at least 1")
    if not 0.0 < pole_latitude < 90.0:
        raise ValueError("pole_latitude must be strictly between 0 and 90")

    data = json.loads(icosahedron_path.read_text(encoding="utf-8"))
    vertices = {
        int(vertex["id"]): normalize((vertex["x"], vertex["y"], vertex["z"]))
        for vertex in data["vertices"]
    }

    triangles: list[Triangle] = []
    for face in data["faces"]:
        face_code = str(face["id"])
        sub_codes = str(face["subtrianglesids"])
        if len(face_code) != 1 or len(sub_codes) != 16:
            raise ValueError(f"Invalid face definition for {face_code!r}")

        face_corners = tuple(vertices[int(vertex_id)] for vertex_id in face["vertices"])
        if len(face_corners) != 3:
            raise ValueError(f"Face {face_code!r} does not have three vertices")

        for index, corners in enumerate(subdivide(face_corners)):  # type: ignore[arg-type]
            ring = densified_ring(corners, segments_per_side)
            corner_latitudes = [to_lon_lat(corner)[1] for corner in corners]
            pole_vertex = any(abs(latitude) > pole_latitude for latitude in corner_latitudes)
            contains_pole = contains_direction(corners, (0.0, 0.0, 1.0)) or contains_direction(
                corners, (0.0, 0.0, -1.0)
            )
            center = normalize(
                (
                    sum(corner[0] for corner in corners),
                    sum(corner[1] for corner in corners),
                    sum(corner[2] for corner in corners),
                )
            )
            sub_code = sub_codes[index]
            triangles.append(
                Triangle(
                    code=face_code + sub_code,
                    face_code=face_code,
                    sub_code=sub_code,
                    orientation="down" if index in {2, 4, 7, 9, 12, 14} else "up",
                    corners=corners,
                    ring=ring,
                    label_point=to_lon_lat(center),
                    pole_vertex=pole_vertex,
                    contains_pole=contains_pole,
                    crosses_antimeridian=crosses_antimeridian(ring),
                )
            )

    if len(triangles) != 320 or len({triangle.code for triangle in triangles}) != 320:
        raise ValueError("Expected 320 uniquely coded level-2 triangles")
    return triangles


def geometry_blob(geometry_type: str, coordinates: Sequence[LonLat]) -> bytes:
    """Encode a Point or Polygon as a GeoPackage geometry BLOB in EPSG:4326."""
    if geometry_type == "POINT":
        if len(coordinates) != 1:
            raise ValueError("A point must contain exactly one coordinate")
        x, y = coordinates[0]
        wkb = struct.pack("<BI2d", 1, 1, x, y)
        envelope = (x, x, y, y)
    elif geometry_type == "POLYGON":
        if len(coordinates) < 4 or coordinates[0] != coordinates[-1]:
            raise ValueError("A polygon ring must be closed and contain at least four points")
        wkb = struct.pack("<BIII", 1, 3, 1, len(coordinates))
        wkb += b"".join(struct.pack("<2d", x, y) for x, y in coordinates)
        xs, ys = zip(*coordinates)
        envelope = (min(xs), max(xs), min(ys), max(ys))
    else:
        raise ValueError(f"Unsupported geometry type: {geometry_type}")

    # GeoPackageBinary header: magic, version, little-endian + XY envelope,
    # SRS id, followed by min-x, max-x, min-y, max-y and standard WKB.
    header = b"GP" + struct.pack("<BBi4d", 0, 3, 4326, *envelope)
    return header + wkb


def create_core_tables(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        -- 0x47504B47, the GeoPackage application id ('GPKG').
        PRAGMA application_id = 1196444487;
        PRAGMA user_version = 10300;
        PRAGMA foreign_keys = ON;

        CREATE TABLE gpkg_spatial_ref_sys (
            srs_name TEXT NOT NULL,
            srs_id INTEGER NOT NULL PRIMARY KEY,
            organization TEXT NOT NULL,
            organization_coordsys_id INTEGER NOT NULL,
            definition TEXT NOT NULL,
            description TEXT
        );

        CREATE TABLE gpkg_contents (
            table_name TEXT NOT NULL PRIMARY KEY,
            data_type TEXT NOT NULL,
            identifier TEXT UNIQUE,
            description TEXT DEFAULT '',
            last_change DATETIME NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            min_x DOUBLE,
            min_y DOUBLE,
            max_x DOUBLE,
            max_y DOUBLE,
            srs_id INTEGER,
            FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id)
        );

        CREATE TABLE gpkg_geometry_columns (
            table_name TEXT NOT NULL,
            column_name TEXT NOT NULL,
            geometry_type_name TEXT NOT NULL,
            srs_id INTEGER NOT NULL,
            z TINYINT NOT NULL,
            m TINYINT NOT NULL,
            PRIMARY KEY (table_name, column_name),
            FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id),
            FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name)
        );
        """
    )
    connection.executemany(
        """INSERT INTO gpkg_spatial_ref_sys
           (srs_name, srs_id, organization, organization_coordsys_id,
            definition, description)
           VALUES (?, ?, ?, ?, ?, ?)""",
        [
            ("Undefined Cartesian SRS", -1, "NONE", -1, "undefined", "undefined Cartesian coordinate reference system"),
            ("Undefined geographic SRS", 0, "NONE", 0, "undefined", "undefined geographic coordinate reference system"),
            ("WGS 84 geodetic", 4326, "EPSG", 4326, WGS84_WKT, "longitude/latitude coordinates on WGS 84"),
        ],
    )


def create_feature_layer(
    connection: sqlite3.Connection,
    layer_name: str,
    geometry_type: str,
    description: str,
) -> None:
    # Layer names are constants controlled by this module, not user input.
    connection.execute(
        f"""CREATE TABLE \"{layer_name}\" (
                fid INTEGER PRIMARY KEY AUTOINCREMENT,
                geom BLOB NOT NULL,
                code TEXT NOT NULL,
                face_code TEXT NOT NULL,
                sub_code TEXT NOT NULL,
                orientation TEXT NOT NULL,
                pole_vertex INTEGER NOT NULL,
                contains_pole INTEGER NOT NULL,
                crosses_antimeridian INTEGER NOT NULL
            )"""
    )
    connection.execute(
        """INSERT INTO gpkg_contents
           (table_name, data_type, identifier, description,
            min_x, min_y, max_x, max_y, srs_id)
           VALUES (?, 'features', ?, ?, -180, -90, 180, 90, 4326)""",
        (layer_name, layer_name, description),
    )
    connection.execute(
        """INSERT INTO gpkg_geometry_columns
           (table_name, column_name, geometry_type_name, srs_id, z, m)
           VALUES (?, 'geom', ?, 4326, 0, 0)""",
        (layer_name, geometry_type),
    )


def triangle_row(triangle: Triangle) -> tuple[object, ...]:
    return (
        sqlite3.Binary(geometry_blob("POLYGON", triangle.ring)),
        triangle.code,
        triangle.face_code,
        triangle.sub_code,
        triangle.orientation,
        int(triangle.pole_vertex),
        int(triangle.contains_pole),
        int(triangle.crosses_antimeridian),
    )


def insert_triangles(
    connection: sqlite3.Connection,
    layer_name: str,
    triangles: Iterable[Triangle],
) -> None:
    connection.executemany(
        f"""INSERT INTO \"{layer_name}\"
            (geom, code, face_code, sub_code, orientation,
             pole_vertex, contains_pole, crosses_antimeridian)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (triangle_row(triangle) for triangle in triangles),
    )


def write_geopackage(output_path: Path, triangles: Sequence[Triangle], force: bool) -> None:
    if output_path.exists():
        if not force:
            raise FileExistsError(f"{output_path} already exists; pass --force to replace it")
        output_path.unlink()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(output_path)
    try:
        with connection:
            create_core_tables(connection)
            create_feature_layer(connection, "triangles", "POLYGON", "All 320 level-2 Fullercode triangles")
            create_feature_layer(connection, "labels", "POINT", "Label points carrying the two-character Fullercode")
            create_feature_layer(connection, "poles", "POLYGON", "Triangles containing a geographic pole or with a structural vertex beyond the polar latitude limit")
            create_feature_layer(connection, "antimeridian", "POLYGON", "Non-polar triangles with a densified segment crossing the antimeridian")

            insert_triangles(connection, "triangles", triangles)
            insert_triangles(connection, "poles", (triangle for triangle in triangles if triangle.is_polar))
            insert_triangles(
                connection,
                "antimeridian",
                (
                    triangle
                    for triangle in triangles
                    if not triangle.is_polar and triangle.crosses_antimeridian
                ),
            )
            connection.executemany(
                """INSERT INTO labels
                    (geom, code, face_code, sub_code, orientation,
                    pole_vertex, contains_pole, crosses_antimeridian)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    (
                        sqlite3.Binary(geometry_blob("POINT", (triangle.label_point,))),
                        triangle.code,
                        triangle.face_code,
                        triangle.sub_code,
                        triangle.orientation,
                        int(triangle.pole_vertex),
                        int(triangle.contains_pole),
                        int(triangle.crosses_antimeridian),
                    )
                    for triangle in triangles
                ),
            )
    except Exception:
        connection.close()
        if output_path.exists():
            output_path.unlink()
        raise
    finally:
        connection.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--icosahedron",
        type=Path,
        default=DEFAULT_ICOSAHEDRON,
        help=f"input icosahedron JSON (default: {DEFAULT_ICOSAHEDRON})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"output GeoPackage (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--segments-per-side",
        type=int,
        default=4,
        help="great-circle segments per triangle side (default: 4)",
    )
    parser.add_argument(
        "--pole-latitude",
        type=float,
        default=85.0,
        help="absolute latitude defining the poles layer (default: 85)",
    )
    parser.add_argument("--force", action="store_true", help="replace an existing output file")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    triangles = make_triangles(
        args.icosahedron.resolve(),
        segments_per_side=args.segments_per_side,
        pole_latitude=args.pole_latitude,
    )
    write_geopackage(args.output.resolve(), triangles, force=args.force)

    pole_count = sum(triangle.is_polar for triangle in triangles)
    antimeridian_count = sum(
        not triangle.is_polar and triangle.crosses_antimeridian for triangle in triangles
    )
    print(f"GeoPackage written to: {args.output.resolve()}")
    print(f"triangles: {len(triangles)}")
    print(f"labels: {len(triangles)}")
    print(f"poles: {pole_count}")
    print(f"antimeridian: {antimeridian_count}")


if __name__ == "__main__":
    main()
