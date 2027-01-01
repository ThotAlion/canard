"""Face au mur, comparaison des distances mesurées et vraies : 9 distances jusqu'à 4,2 m pour
le faisceau avant, puis les 24 faisceaux à 4 m."""
import math

from campagne.banc import Banc
from sim.world import GEO

TITRE = "Portée et précision des télémètres"
MONDE = "banc"


def run(b: Banc) -> None:
    pires = []

    def mesurer(faisceau: int, distance: float) -> None:
        # Mur en x = 0 ; le faisceau visé regarde vers l'ouest.
        angle = GEO.ring_angles[faisceau]
        rayon = GEO.ring_radius * math.cos(angle - GEO.ring_mounts[faisceau // 3])
        b.placer(distance + rayon, 3, 180 - math.degrees(angle))
        b.note(f"Faisceau {faisceau} à {distance * 1000:.0f} mm du mur")
        lectures = []
        for _ in range(10):
            b.pause(0.05)
            mm, statut = b.tele()["sensors"]["ring"][faisceau]
            lectures.append(mm if statut == 0 else math.inf)
        vraie = (b.etat()["pose"]["x"] - rayon) * 1000
        erreur = max(abs(m - vraie) for m in lectures)
        # Rapport à la tolérance du RBE : max(30 mm, 5 %)
        pires.append({"faisceau": faisceau, "vraie_mm": round(vraie), "erreur_mm": round(erreur, 1),
                      "part_tolerance": round(erreur / max(30, 0.05 * vraie), 3)})

    for distance in (0.05, 0.10, 0.25, 0.50, 1.0, 2.0, 3.0, 4.0, 4.2):
        mesurer(1, distance)
    for faisceau in range(24):
        mesurer(faisceau, 4.0)
    b.mesures = {"points": pires}
    b.verifier("PER-001", "Faisceaux présents dans la télémétrie", len(b.tele()["sensors"]["ring"]), "==", 24)
    b.verifier("PER-002", "Pire erreur, en part de la tolérance", max(p["part_tolerance"] for p in pires), "<=", 1.0)
