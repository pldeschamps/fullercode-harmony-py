import math
import numpy as np

# --- Données initiales ---
v1 = np.array([-0.414682220851542, 0.655962408702304, 0.630675807431286], dtype=np.float64)  # vecteur 1 (CHINA)
v2 = np.array([0.420152428828912, 0.078145249043253, 0.904082549660778], dtype=np.float64)   # vecteur 2 (NORWAY)

# --- Normalisation de l'axe de rotation ---
axis = v2 / np.linalg.norm(v2)

# --- Fonction de rotation de Rodrigues ---
def rodrigues_rotate(v, k, theta):
    """
    Fait tourner le vecteur v autour de l'axe unitaire k d'un angle theta (en radians).
    """
    v = np.array(v, dtype=np.float64)
    k = np.array(k, dtype=np.float64)
    return v * math.cos(theta) + np.cross(k, v) * math.sin(theta) + k * (np.dot(k, v)) * (1 - math.cos(theta))

# --- Calcul des rotations ---
labels = {1: "vecteur6", 2: "vecteur5", 3: "vecteur4", 4: "vecteur3"}

print("Rotation du vecteur 1 autour du vecteur 2 d'un cinquième de tour (72°) à chaque étape :\n")
print("label, angle_deg, x, y, z")

for m in [1, 2, 3, 4]:
    theta = 2 * math.pi * m / 5.0  # 1/5, 2/5, 3/5, 4/5 de tour
    v_rot = rodrigues_rotate(v1, axis, theta)
    print(f"{labels[m]},{360*m/5:.12f},{v_rot[0]:.16f},{v_rot[1]:.16f},{v_rot[2]:.16f}")

