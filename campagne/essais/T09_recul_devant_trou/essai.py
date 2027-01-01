"""Robot arrêté face à la fosse : translations tentées dans 12 directions, puis rotation. Deux
capteurs de sol voient la fosse, à 30° de part et d'autre : seul un recul à 120° ou plus des deux doit être accepté."""
import math

from campagne.banc import Banc, deplacement, ecart_angle

TITRE = "Mouvements autorisés devant un trou"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    erreurs, distances = [], {}
    for d in range(0, 360, 30):
        b.placer(7.885, 3.0)
        permis = 150 <= d <= 210
        b.note(f"Direction {d}° par rapport au trou : {'recul attendu' if permis else 'refus attendu'}")
        depart = b.etat()
        b.rouler_monde(d, 0.15, 0, duree=0.7)
        distances[d] = round(math.hypot(*deplacement(depart, b.arreter(0.4))) * 1000, 1)
        if (distances[d] > 20) != permis:
            erreurs.append(d)
    b.placer(7.885, 3.0)
    b.note("Rotation : refus attendu")
    depart = b.etat()
    b.rouler(wz=1.0, duree=1)
    rotation = abs(math.degrees(ecart_angle(b.etat()["pose"]["heading"], depart["pose"]["heading"])))
    b.mesures = {"deplacement_mm": distances, "rotation_deg": rotation}
    b.verifier("SAF-002", "Directions mal traitées sur 12", len(erreurs), "==", 0)
    b.verifier("SAF-002", "Rotation résiduelle", rotation, "<=", 2, "°")
