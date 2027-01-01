"""Consigne de 0,46 m/s, maximum des moteurs, dans 8 directions ; la vitesse vraie est relevée en régime établi."""
from campagne.banc import Banc, vitesse

TITRE = "Vitesse de translation maximale"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    mesures = {}
    for d in range(0, 360, 45):
        b.placer(3, 3)
        b.note(f"Direction {d}° : vitesse maximale")
        etats = b.rouler_monde(d, 0.46, 0, duree=2.8)
        regime = [vitesse(e) for e in etats[-30:]]
        mesures[d] = sum(regime) / len(regime)
        b.arreter(0.4)
    b.mesures = {"vitesse_m_s": mesures}
    b.verifier("INT-005", "XL-330 répondant en Dynamixel 2.0", sum(s is not None for s in b.tele()["servos"]), "==", 3)
    b.verifier("MOB-004", "Vitesse établie en marche avant", mesures[0], ">=", 0.44, "m/s")
    b.verifier("MOB-004", "Vitesse établie la plus faible des 8 directions", min(mesures.values()), ">=", 0.38, "m/s")
