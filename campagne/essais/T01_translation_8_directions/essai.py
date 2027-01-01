"""Le robot, cap fixe, parcourt 1 m à 0,2 m/s dans 8 directions depuis le centre du banc."""
import math

from campagne.banc import Banc, deplacement, ecart_angle, vitesse

TITRE = "Translation dans 8 directions sans changer de cap"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    lateral, cap, erreur = [], [], []
    for d in range(0, 360, 45):
        b.placer(3, 3)
        b.note(f"Direction {d}° : 1 m à 0,2 m/s")
        depart = b.etat()
        etats = b.rouler_monde(d, 0.2, 0, duree=8, jusqua=lambda e: math.hypot(*deplacement(depart, e)) >= 1)
        fin = b.arreter()
        dx, dy = deplacement(depart, fin)
        a = math.radians(d)
        lateral.append(abs(-dx * math.sin(a) + dy * math.cos(a)) * 1000)
        cap.append(abs(math.degrees(ecart_angle(fin["pose"]["heading"], depart["pose"]["heading"]))))
        regime = [vitesse(e) for e in etats[15:]]
        erreur.append(abs(sum(regime) / len(regime) - 0.2) / 0.2 * 100)
    b.mesures = {"ecart_lateral_mm": lateral, "ecart_cap_deg": cap, "erreur_vitesse_pct": erreur}
    b.verifier("MOB-002", "Écart de cap maximal", max(cap), "<=", 10, "°")
    b.verifier("MOB-002", "Écart latéral maximal", max(lateral), "<=", 100, "mm")
    b.verifier("CTL-003", "Erreur de vitesse maximale en régime établi", max(erreur), "<=", 15, "%")
