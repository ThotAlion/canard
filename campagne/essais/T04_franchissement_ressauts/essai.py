"""Montée sur une plaque de 3 mm à 0,2 m/s sous 8 orientations, puis passage sur une plaque de 10 mm :
les capteurs de sol ne doivent signaler aucun trou."""
from campagne.banc import Banc

TITRE = "Franchissement de ressauts sans fausse alerte"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    debut = b.etat()["t"]
    franchis = 0
    for cap in range(0, 360, 45):
        b.placer(7.7, 5.05, cap)
        b.note(f"Ressaut de 3 mm, robot orienté à {cap}°")
        etats = b.rouler_monde(0, 0.2, cap, duree=6, jusqua=lambda e: e["pose"]["x"] > 8.4)
        franchis += etats[-1]["pose"]["x"] > 8.4
    b.arreter()
    b.placer(6.8, 5.1)
    b.note("Descente d'une plaque de 10 mm")
    b.rouler(vx=-0.15, duree=5, jusqua=lambda e: e["pose"]["x"] < 5.9)
    b.note("Approche de la plaque de 10 mm")
    b.rouler(vx=0.15, duree=3)
    b.arreter()
    alertes = len(b.evenements("hole_measured", debut))
    b.mesures = {"franchis": franchis, "alertes": alertes}
    b.verifier("MOB-007", "Orientations franchies sur 8", franchis, "==", 8)
    b.verifier("PER-008", "Fausses détections de trou", alertes, "==", 0)
