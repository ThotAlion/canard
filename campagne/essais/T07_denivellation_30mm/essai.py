"""Approche d'un creux de 30 mm à 0,2 m/s sous 12 orientations : il doit être détecté à chaque fois."""
from campagne.banc import Banc, marge_roue

TITRE = "Détection d'une dénivellation de 30 mm"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    detectes, marges = 0, {}
    for cap in range(0, 360, 30):
        b.placer(7.55, 1.0, cap)
        b.note(f"Creux de 30 mm, robot orienté à {cap}°")
        b.rouler_monde(0, 0.2, cap, duree=2.6)
        detectes += b.tele()["sensors"]["cliffs"] != 0
        marges[cap] = round(marge_roue(b.etat(), 8.0) * 1000, 1)
    b.mesures = {"marge_roue_mm": marges}
    b.verifier("PER-004", "Passages détectés sur 12", detectes, "==", 12)
    b.verifier("PER-004", "Marge minimale entre roue et bord à l'arrêt", min(marges.values()), ">=", 0, "mm")
