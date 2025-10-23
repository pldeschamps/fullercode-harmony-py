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

#v1 = np.array([-0.414682220851542, 0.655962408702304, 0.630675807431286], dtype=np.float64)  # vecteur 1 (CHINA)
#v2 = np.array([0.420152428828912, 0.078145249043253, 0.904082549660778], dtype=np.float64)   # vecteur 2 (NORWAY)

# --- function of normalization ---
def normalize(v):
    norm = np.linalg.norm(v)
    if norm == 0:
        return v
    return v / norm



# --- Fonction de rotation (formule de Rodrigues) ---
def rodrigues_rotate(v, k, theta):
    v = np.array(v, dtype=np.float64)
    k = np.array(k, dtype=np.float64)
    return v * math.cos(theta) + np.cross(k, v) * math.sin(theta) + k * (np.dot(k, v)) * (1 - math.cos(theta))

# --- Dictionary of vectors to make a json file ---
vertices = []
def append_vertex(id, vec):
    vertices.append({"id": id, "x": float(vec[0]), "y": float(vec[1]), "z": float(vec[2])})
# Vecteur 1
append_vertex(1, vectors[1])
# Vecteur 2
append_vertex(2, vectors[2])
#vertices.append({"id": 1, "x": float(vectors[1][0]), "y": float(vectors[1][1]), "z": float(vectors[1][2])})

# Vecteur 2
#vertices.append({"id": 2, "x": float(v2[0]), "y": float(v2[1]), "z": float(v2[2])})

# Vecteurs 3–6 obtenus par rotation de v1 autour de v2
labels = {1: 6, 2: 5, 3: 4, 4: 3}
# --- Normalisation de l'axe ---
axis = normalize(vectors[2])
for m in [1, 2, 3, 4]:
    theta = 2 * math.pi * m / 5.0
    v_rot = rodrigues_rotate(vectors[1], axis, theta)
    vectors[labels[m]] = v_rot
    append_vertex(labels[m], v_rot)
    #vertices.append({"id": labels[m], "x": float(v_rot[0]), "y": float(v_rot[1]), "z": float(v_rot[2])})

# Vecteurs 7–12 obtenus par symétrie centrale des vecteurs 1–6
for i in range(1, 7):
    v_sym = -vectors[i]
    vectors[i + 6] = v_sym
    append_vertex(i + 6, v_sym)

# --- Création du dictionnaire final ---
data = {"vertices": vertices}

# --- Écriture dans un fichier JSON ---
with open("vertices3.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("✅ Fichier 'vertices.json' créé avec succès !")
