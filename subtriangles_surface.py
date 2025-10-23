import math
import numpy as np
import json

# --- Array of verctors of fuller icosahedron vertices ---
vectors = []

# --- add 13 vectors ---
vectors.extend([None] * 13)  # Placeholder for 13 vectors

#vectors[0]= np.array([0.0, 0.0, 1], dtype=np.float64)  # North pole, for reference
vectors[1]= np.array([-0.414682220851542, 0.655962408702304, 0.630675807431286], dtype=np.float64)  # vecteur 1 (CHINA)
vectors[2]= np.array([0.420152428828912, 0.078145249043253, 0.904082549660778], dtype=np.float64)   # vecteur 2 (NORWAY)
vectors[3]= np.array([0.5188367348275258, 0.8354203781459196, 0.1813318349657353], dtype=np.float64)  # vecteur 3 (ARABIAN SEA)

# --- spherical surface ---
# Function to calculate the spherical surface of a triangle
# S = 2\atan2(∣det(A,B,C)∣,1+A⋅B+B⋅C+C⋅A)
def spherical_surface(vectors):
    A = vectors[0]
    B = vectors[1]
    C = vectors[2]
    det = np.linalg.det(np.array([A, B, C]))
    dot_product = np.dot(A, B) + np.dot(B, C) + np.dot(C, A)
    S = 2 * math.atan2(abs(det), 1 + dot_product)
    return S
surface_tr = spherical_surface([vectors[1], vectors[2], vectors[3]])
print(f"Spherical surface of triangle (CHINA, NORWAY, ARABIAN SEA): {surface_tr:.16f} steradians")
print(f"Which is {(surface_tr / (4 * math.pi)) * 100:.16f}% of the total sphere surface.")

# --- vectroial product ---
# Function to calculate the vectorial product of two vectors
def vp(A, B):
    return np.cross(A, B)
# --- midpoint of two unitarian vectors ---
def midpoint(A, B):
    M = A + B
    M /= np.linalg.norm(M)
    return M
# --- subdivide triangle into 4 subtriangles ---
def center_subtriangle(vectors):
    A = vectors[0]
    B = vectors[1]
    C = vectors[2]
    AB = midpoint(A, B)
    BC = midpoint(B, C)
    CA = midpoint(C, A)
    return [AB, BC, CA]
center_sub=center_subtriangle([vectors[1], vectors[2], vectors[3]])
surface_center = spherical_surface(center_sub)
#print(f"surface of 0: {surface_center:.16f} strad, ")
print(f"1/4 center_sub {(surface_center / (4*surface_tr)) * 100:.16f}%")
A_AB=midpoint(vectors[1], center_sub[0])
A_AC=midpoint(vectors[1], center_sub[2])
tr_0= center_subtriangle(center_sub)
sub_triangles=[tr_0,[vectors[1], A_AB, A_AC],
               [tr_0[2], A_AB, A_AC],
               [A_AB,tr_0[2], center_sub[0]],
               [tr_0[0],tr_0[2], center_sub[0]]]
for i in range(5):
    s = spherical_surface(sub_triangles[i])
    print(f"subtriangle {i} surface: {s:.4f} sterad, {(s / surface_tr) * 100:.2f}%")

# --- calculate incircle radius of triangle ---
def incircle_radius(vectors):
    A = vectors[0]
    B = vectors[1]
    C = vectors[2]
    a = math.acos(np.dot(B, C))
    b = math.acos(np.dot(C, A))
    c = math.acos(np.dot(A, B))
    s = (a + b + c) / 2
    tan_r = math.sqrt(math.tan(s / 2) * math.tan((s - a) / 2) * math.tan((s - b) / 2) * math.tan((s - c) / 2))
    r = 2 * math.atan(tan_r)
    return r

for i in range(5):
    r = incircle_radius(sub_triangles[i])
    print(f"incircle radius subtriangle {i}: {r:.6f} radians, {math.degrees(r):.3f} degrees")
# --- gravity center of triangle ---
def gravity_center(vectors):
    gravity_vector = vectors[0] + vectors[1] + vectors[2]
    gravity_vector /= np.linalg.norm(gravity_vector)
    return gravity_vector
gravity_tri = gravity_center([vectors[1], vectors[2], vectors[3]])
print(f"gravity center triangle: {gravity_tri[0]:.3f} {gravity_tri[1]:.3f} {gravity_tri[2]:.3f}")
gc = [None] * 5
for i in range(5):
    gc[i] = gravity_center(sub_triangles[i])
dots=[]
dots.append(np.dot(gc[4], gc[0]))
for i in range(3):
    dots.append(np.dot(gc[i+1], gc[i+2]))
for i in range(4):
    print(f"angle gc {i}- : {math.acos(dots[i]):.6f} ster")

# --- calculate by dichotomy the angle between the new AB (new center_sub[0]) and gravity_tri so that the spherical surface of the new triangle [new AB, new BC, new CA] is equal to the triangle surface_tr /16 ---

def rotate_vector(v, axis, angle):
    v = np.array(v, dtype=np.float64)
    axis = np.array(axis, dtype=np.float64)
    return (v * math.cos(angle) +
            np.cross(axis, v) * math.sin(angle) +
            axis * np.dot(axis, v) * (1 - math.cos(angle)))

def surface_dichotomy_0(v0, axis, angle,target_surface):
    test_angle = angle/2
    delta_angle = angle/4
    for _ in range(200):
        test_v = rotate_vector(v0, axis, test_angle)
        test_tri = [test_v, rotate_vector(test_v,gravity_tri,2*math.pi/3), rotate_vector(test_v,gravity_tri,4*math.pi/3)]
        test_surface = spherical_surface(test_tri)
        if abs(test_surface - target_surface) < 1e-10:
            return test_angle
        else:
            if test_surface > target_surface:
                test_angle -= delta_angle
            else:
                test_angle += delta_angle
            delta_angle /= 2
    return test_angle

# --- start by tr_0[2] which is the midpoint of AB ---
cos_omega = np.dot(gravity_tri, tr_0[2])
axis = np.cross(gravity_tri, tr_0[2])

# --- start by vectors[1] which is CHINA ---
#cos_omega = np.dot(gravity_tri, vectors[1])
#axis = np.cross(gravity_tri, vectors[1])

axis /= np.linalg.norm(axis)
target_surface = surface_tr / 16
anglemax = math.acos(cos_omega)

# --- test the surface at anglemax ---
test_v = rotate_vector(gravity_tri, axis, anglemax)
test_tri = [test_v, rotate_vector(test_v,gravity_tri,2*math.pi/3), rotate_vector(test_v,gravity_tri,4*math.pi/3)]
test_surface = spherical_surface(test_tri)
print(f"At angle max {anglemax:.5f} radians, {math.degrees(anglemax):.3f} degrees, surface is {test_surface:.5f} sterad, {(test_surface / surface_tr) * 100:.3f}%")

print(f"target surface is {target_surface:.5f} sterad, {(target_surface / surface_tr) * 100:.3f}%")

angle = surface_dichotomy_0(gravity_tri, axis, anglemax, target_surface)
print(f"Angle max: {anglemax:.5f} radians, {math.degrees(anglemax):.3f} degrees")
print(f"Angle found by dichotomy: {angle:.16f} radians, {math.degrees(angle):.3f} degrees")

new_AB = rotate_vector(gravity_tri, axis,angle)
new_tr0 = [new_AB, rotate_vector(new_AB,gravity_tri,2*math.pi/3), rotate_vector(new_AB,gravity_tri,4*math.pi/3)]

new_sub_triangles=[new_tr0,[vectors[1], A_AB, A_AC],
               [new_tr0[0], A_AB, A_AC],
               [A_AB,new_tr0[0], center_sub[0]],
               [new_tr0[0],new_tr0[2], center_sub[0]]]
for i in range(5):
    s = spherical_surface(new_sub_triangles[i])
    print(f"new subtriangle {i} surface: {s:.5f} sterad, {(s / surface_tr) * 100:.3f}%")


for i in range(5):
    r = incircle_radius(new_sub_triangles[i])
    print(f"incircle radius new subtriangle {i}: {r:.6f} radians, {math.degrees(r):.3f} degrees")

print()

# --- calculate by dichotomy the angle between the vectros[1] and new A_AB so that the spherical surface of the new triangle [A, new A_AB, new A_AC] is equal to the triangle surface_tr /16 ---

""" def surface_dichotomy_1(v0, axis1, axis2, angle,target_surface):
    test_angle = angle
    delta_angle = angle/2
    for _ in range(200):
        test_v = rotate_vector(v0, axis1, test_angle)
        test_v2 = rotate_vector(v0, axis2, test_angle)
        test_tri = [vectors[1], test_v, test_v2]
        test_surface = spherical_surface(test_tri)
        if abs(test_surface - target_surface) < 1e-10:
            return test_angle
        else:
            if test_surface > target_surface:
                test_angle -= delta_angle
            else:
                test_angle += delta_angle
            delta_angle /= 2
    return test_angle

# --- start by A_AB which is the midpoint of AB ---
cos_omega = np.dot(vectors[1], A_AB)
axis = np.cross(vectors[1], vectors[2])
axis2 = np.cross(vectors[1], vectors[3])

# --- start by AB which is CHINA ---
#cos_omega = np.dot(vectors[1], AB)
#axis = np.cross(vectors[1], AB)

axis /= np.linalg.norm(axis)
axis2 /= np.linalg.norm(axis2)
target_surface = surface_tr / 16
anglemax = math.acos(cos_omega)

# --- test the surface at anglemax ---
test_v = rotate_vector(vectors[1], axis, anglemax)
test_v2 = rotate_vector(vectors[1], axis2, anglemax)
test_tri = [vectors[1],test_v, test_v2]
test_surface = spherical_surface(test_tri)
print(f"At angle max, tr_1= {anglemax:.5f} radians, {math.degrees(anglemax):.3f} degrees, surface is {test_surface:.5f} sterad, {(test_surface / surface_tr) * 100:.3f}%")

angle = surface_dichotomy_1(vectors[1], axis,axis2, anglemax, target_surface)
print(f"Angle max: {anglemax:.5f} radians, {math.degrees(anglemax):.3f} degrees")
print(f"Angle A_AB found by dichotomy: {angle:.5f} radians, {math.degrees(angle):.3f} degrees")

new_A_AB = rotate_vector(vectors[1], axis,angle)
new_A_AC = rotate_vector(vectors[1], axis2,angle)

new_new_sub_triangles=[new_tr0,[vectors[1], new_A_AB, new_A_AC],
               [new_tr0[0], new_A_AB, new_A_AC],
               [new_A_AB,new_tr0[0], center_sub[0]],
               [new_tr0[0],new_tr0[2], center_sub[0]]]
for i in range(5):
    s = spherical_surface(new_new_sub_triangles[i])
    print(f"new new subtriangle {i} surface: {s:.5f} sterad, {(s / surface_tr) * 100:.3f}%")

# --- calculate new distances between gravity centers ---
new_gc = [None] * 5
for i in range(5):
    new_gc[i] = gravity_center(new_new_sub_triangles[i])
new_dots=[]
new_dots.append(np.dot(new_gc[4], new_gc[0]))
for i in range(3):
    new_dots.append(np.dot(new_gc[i+1], new_gc[i+2]))
for i in range(4):
    print(f"dot product new gc {i}- : {math.acos(new_dots[i]):.6f}") """

# --- calculate by dichotomy the angle between the vectros[1] and new A_AB so that the spherical surface of the new triangle [A, new A_AB, new A_AC] is equal to the surface of tr 3 ---

print("\nRecalculating surf tr1 = surf tr3\n")

def surface_dichotomy_2(v0, axis1, axis2, angle,target_surface):
    test_angle = angle
    delta_angle = angle/2
    for _ in range(200):
        test_v = rotate_vector(v0, axis1, test_angle)
        test_v2 = rotate_vector(v0, axis2, test_angle)
        test_tri = [vectors[1], test_v, test_v2]
        test_surface = spherical_surface(test_tri)
        test_surface2 = spherical_surface([test_v, new_tr0[0], center_sub[0]])
        if abs(test_surface - test_surface2) < 1e-10:
            return test_angle
        else:
            if test_surface > test_surface2:
                test_angle -= delta_angle
            else:
                test_angle += delta_angle
            delta_angle /= 2
    return test_angle

# --- start by A_AB which is the midpoint of AB ---
cos_omega = np.dot(vectors[1], A_AB)
axis = np.cross(vectors[1], vectors[2])
axis2 = np.cross(vectors[1], vectors[3])

# --- start by AB which is CHINA ---
#cos_omega = np.dot(vectors[1], AB)
#axis = np.cross(vectors[1], AB)

axis /= np.linalg.norm(axis)
axis2 /= np.linalg.norm(axis2)
anglemax = math.acos(cos_omega)

angle = surface_dichotomy_2(vectors[1], axis,axis2, anglemax, target_surface)
print(f"Angle max: {anglemax:.5f} radians, {math.degrees(anglemax):.3f} degrees")
print(f"Angle A_AB found by dichotomy: {angle:.16f} radians, {math.degrees(angle):.3f} degrees")

new_A_AB = rotate_vector(vectors[1], axis,angle)
new_A_AC = rotate_vector(vectors[1], axis2,angle)

new_new_sub_triangles=[new_tr0,[vectors[1], new_A_AB, new_A_AC],
               [new_tr0[0], new_A_AB, new_A_AC],
               [new_A_AB,new_tr0[0], center_sub[0]],
               [new_tr0[0],new_tr0[2], center_sub[0]]]
for i in range(5):
    s = spherical_surface(new_new_sub_triangles[i])
    print(f"new new subtriangle {i} surface: {s:.5f} sterad, {(s / surface_tr) * 100:.3f}%")

for i in range(5):
    r = incircle_radius(new_new_sub_triangles[i])
    print(f"incircle radius new subtriangle {i}: {r:.6f} radians, {math.degrees(r):.3f} degrees")

"""new_gc = [None] * 5
for i in range(5):
    new_gc[i] = gravity_center(new_new_sub_triangles[i])
new_dots=[]
new_dots.append(np.dot(new_gc[4], new_gc[0]))
for i in range(3):
    new_dots.append(np.dot(new_gc[i+1], new_gc[i+2]))
for i in range(4):
    print(f"dot product new gc {i}-x: {math.acos(new_dots[i]):.6f}")"""