"""Un tour complet à 4,4 rad/s dans chaque sens, au centre du banc."""
import math

from campagne.banc import Banc, deplacement, ecart_angle

TITRE = "Rotation sur place"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    ecarts, vitesses, tours = [], [], []
    for sens, nom in ((1, "gauche"), (-1, "droite")):
        b.placer(3, 3)
        b.note(f"Un tour vers la {nom} à 4,4 rad/s")
        depart = b.etat()
        etats = b.rouler(wz=4.4 * sens, duree=2.3)
        etats.append(b.arreter())
        ecarts.append(max(math.hypot(*deplacement(depart, e)) for e in etats) * 1000)
        tours.append(abs(math.degrees(sum(ecart_angle(q["pose"]["heading"], p["pose"]["heading"])
                                          for p, q in zip(etats, etats[1:])))))
        regime = [abs(e["velocity"]["wz"]) for e in etats[15:-1]]
        vitesses.append(sum(regime) / len(regime))
    b.mesures = {"deplacement_centre_mm": ecarts, "vitesse_rad_s": vitesses, "angle_deg": tours}
    b.verifier("MOB-003", "Angle parcouru au minimum", min(tours), ">=", 360, "°")
    b.verifier("MOB-003", "Déplacement maximal du centre", max(ecarts), "<=", 50, "mm")
    b.verifier("MOB-005", "Vitesse de rotation établie minimale", min(vitesses), ">=", 4.0, "rad/s")
