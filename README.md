# Harmonizing fullercode
fullercode https://github.com/pldeschamps/fullercode-js is a geocode system in which sperical triangles are divided in 16 smaller triangles.
However it is not possible to divide an equilateral spherical triangle in 16 identical triangles.

First, the global surface of the Earth is divided in 20 triangles according to https://www.researchgate.net/publication/334307604_Dymaxion_Map_Transformations_-_Technical_White_Paper.
lon_norway.py calculates the longitude of Norway with 16 digits.
fuller_icos_jason_maker.py calculates the coordinates of all the vertices of the North hemisphere with 16 digits.

To harmonize the division of the first level 20 spherical triangles, subtriangles_surface.py calculates the subtriangles coordinates in order to harmonize the surfaces of the subtriangles.
