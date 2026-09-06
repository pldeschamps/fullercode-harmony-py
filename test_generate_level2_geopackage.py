import sqlite3
import tempfile
import unittest
from pathlib import Path

from generate_level2_geopackage import (
    DEFAULT_ICOSAHEDRON,
    make_triangles,
    write_geopackage,
)


class GenerateLevel2GeoPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.triangles = make_triangles(DEFAULT_ICOSAHEDRON)

    def test_generates_320_unique_two_character_codes(self):
        self.assertEqual(320, len(self.triangles))
        self.assertEqual(320, len({triangle.code for triangle in self.triangles}))
        self.assertTrue(all(len(triangle.code) == 2 for triangle in self.triangles))

    def test_each_side_has_four_segments(self):
        # Three sides times four segments gives 12 distinct ring positions,
        # plus the closing copy of the first position.
        self.assertTrue(all(len(triangle.ring) == 13 for triangle in self.triangles))
        self.assertTrue(all(triangle.ring[0] == triangle.ring[-1] for triangle in self.triangles))

    def test_requested_geographic_subsets(self):
        self.assertEqual(0, sum(triangle.pole_vertex for triangle in self.triangles))
        self.assertEqual(2, sum(triangle.contains_pole for triangle in self.triangles))
        self.assertEqual(2, sum(triangle.is_polar for triangle in self.triangles))
        self.assertEqual(
            23,
            sum(
                not triangle.is_polar and triangle.crosses_antimeridian
                for triangle in self.triangles
            ),
        )

    def test_writes_expected_layers_and_feature_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "level2.gpkg"
            write_geopackage(output, self.triangles, force=False)
            connection = sqlite3.connect(output)
            try:
                layers = dict(
                    connection.execute(
                        "SELECT table_name, geometry_type_name FROM gpkg_geometry_columns"
                    )
                )
                self.assertEqual(
                    {
                        "triangles": "POLYGON",
                        "labels": "POINT",
                        "poles": "POLYGON",
                        "antimeridian": "POLYGON",
                    },
                    layers,
                )
                self.assertEqual(320, connection.execute("SELECT count(*) FROM triangles").fetchone()[0])
                self.assertEqual(320, connection.execute("SELECT count(*) FROM labels").fetchone()[0])
                self.assertEqual(
                    sum(triangle.is_polar for triangle in self.triangles),
                    connection.execute("SELECT count(*) FROM poles").fetchone()[0],
                )
                self.assertEqual(
                    sum(
                        not triangle.is_polar and triangle.crosses_antimeridian
                        for triangle in self.triangles
                    ),
                    connection.execute("SELECT count(*) FROM antimeridian").fetchone()[0],
                )
                self.assertEqual("ok", connection.execute("PRAGMA integrity_check").fetchone()[0])
                self.assertEqual(0x47504B47, connection.execute("PRAGMA application_id").fetchone()[0])
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main()
