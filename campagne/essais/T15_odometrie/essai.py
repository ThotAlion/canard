"""Quatre lignes droites de 2 m, sous quatre caps différents : comparaison de l'odométrie et de la pose vraie."""
import math

from campagne.banc import Banc, deplacement, ecart_angle

TITRE = "Précision de l'odométrie sur 2 m"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    positions, caps = [], []
    for cap in (0, 90, 180, 270):
        b.placer(2, 3, cap)
        b.commande("odometry_reset")
        b.note(f"2 m en ligne droite, robot orienté à {cap}°")
        depart = b.etat()
        b.rouler_monde(0, 0.2, cap, duree=14, jusqua=lambda e: e["pose"]["x"] - depart["pose"]["x"] >= 2)
        fin, o = b.arreter(), b.tele()["odometry"]
        dx, dy = deplacement(depart, fin)
        a = -depart["pose"]["heading"]
        vrai = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        distance = math.hypot(dx, dy)
        positions.append(math.hypot(o["x"] - vrai[0], o["y"] - vrai[1]) / distance * 100)
        reel = ecart_angle(fin["pose"]["heading"], depart["pose"]["heading"])
        caps.append(abs(math.degrees(ecart_angle(o["heading"], reel))) / distance)
    b.mesures = {"erreur_position_pct": positions, "erreur_cap_deg_par_m": caps}
    b.verifier("CTL-006", "Erreur de position maximale", max(positions), "<=", 5, "% de la distance")
    b.verifier("CTL-006", "Dérive de cap maximale", max(caps), "<=", 1, "°/m")
