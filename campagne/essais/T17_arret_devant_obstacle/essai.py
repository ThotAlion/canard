"""Course à 0,46 m/s vers un mur sous 8 orientations, y compris entre deux télémètres (22,5°)."""
from campagne.banc import Banc, vitesse

TITRE = "Arrêt devant un mur"
MONDE = "banc"
COQUE = 0.12


def run(b: Banc) -> None:
    b.mode("teleop")
    marges, collisions, residuelle = {}, 0, 0.0
    for cap in (0, 11.25, 22.5, 33.75, 45, 135, 202.5, 270):
        b.placer(0.85, 3, cap)
        b.note(f"Mur à 0,46 m/s, robot orienté à {str(cap).replace('.', ',')}°")
        b.rouler_monde(180, 0.46, cap, duree=4)
        e = b.etat()
        marges[cap] = round((e["pose"]["x"] - COQUE) * 1000, 1)
        collisions += e["collisions"]
        residuelle = max(residuelle, vitesse(e))
    b.mesures = {"distance_coque_mur_mm": marges}
    b.verifier("SAF-004", "Distance minimale entre coque et mur", min(marges.values()), ">=", 40, "mm")
    b.verifier("SAF-004", "Collisions", collisions, "==", 0)
    b.verifier("SAF-004", "Vitesse finale maximale", residuelle, "<=", 0.02, "m/s")
