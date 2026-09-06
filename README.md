# Harmonizing fullercode
fullercode https://github.com/pldeschamps/fullercode-js is a geocode system in which sperical triangles are divided in 16 smaller triangles.
However it is not possible to divide an equilateral spherical triangle in 16 identical triangles.

First, the global surface of the Earth is divided in 20 triangles according to https://www.researchgate.net/publication/334307604_Dymaxion_Map_Transformations_-_Technical_White_Paper.
lon_norway.py calculates the longitude of Norway with 16 digits.
fuller_icos_jason_maker.py calculates the coordinates of all the vertices of the North hemisphere with 16 digits.

To harmonize the division of the first level 20 spherical triangles, subtriangles_surface.py calculates the subtriangles coordinates in order to harmonize the surfaces of the subtriangles.

## QGIS GeoPackage

`generate_level2_geopackage.py` generates the 320 two-character Fullercode
triangles in EPSG:4326. Each spherical side is represented by four equal-angle
great-circle segments. The output contains these QGIS layers:

- `triangles`: all 320 polygons;
- `labels`: one label point per polygon, with its two-character `code`;
- `poles`: polygons containing the North or South geographic pole, plus any
  polygon having a structural vertex past the configured absolute latitude
  (85 degrees by default);
- `antimeridian`: non-polar polygons having a densified segment whose longitude
  jumps across +/-180 degrees.

No third-party Python package is required:

```powershell
python generate_level2_geopackage.py
```

Use `--force` to replace an existing output, or `--help` to list the input,
output, segment-count, and pole-latitude options. In QGIS, enable labeling on
the `labels` layer and use its `code` field.

With the current `icosahedron.json`, no structural vertex is past 85 degrees:
the highest absolute latitude among the three corners of a level-2 triangle is
about 82.1889 degrees. The spherical containment test nevertheless identifies
the two triangles containing the geographic poles. The `poles` layer therefore
contains `N8` and `SX`. Because both also cross the antimeridian, excluding
them leaves 23 features in the `antimeridian` layer.
