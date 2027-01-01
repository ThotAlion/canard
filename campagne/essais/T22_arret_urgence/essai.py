"""Arrêt d'urgence pendant la marche, tentatives de reprise, puis réarmement."""
from campagne.banc import Banc, vitesse

TITRE = "Arrêt d'urgence et réarmement"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    b.placer(2, 3)
    b.note("Marche à 0,46 m/s")
    b.rouler(vx=0.46, duree=2)
    t = b.etat()["t"]
    b.commande("estop")
    b.note("Arrêt d'urgence")
    b.pause(1)
    coupures = [e[0] - t for e in b.evenements("motor_en", t) if e[2] == 0]
    refus = {b.commande("mode", mode="teleop"), b.commande("mode", mode="explore"), b.commande("cmd_vel", vx=0.2)}
    b.note("Commandes refusées tant que l'arrêt est verrouillé")
    b.pause(1)
    fin = b.etat()
    b.verifier("SAF-010", "Délai de coupure des moteurs", coupures[0] * 1000 if coupures else 9999, "<=", 100, "ms")
    b.verifier("SAF-010", "Codes HTTP des commandes verrouillées", str(sorted(refus)), "==", "[409]")
    b.verifier("SAF-010", "Vitesse sous arrêt d'urgence", vitesse(fin), "<=", 0.01, "m/s")
    b.commande("estop_reset")
    b.pause(0.5)
    b.verifier("SAF-010", "Moteurs alimentés par le seul réarmement", b.etat()["motor_en"], "==", False)
    b.mode("teleop")
    b.note("Réarmé : la marche reprend")
    b.verifier("SAF-010", "Vitesse après réarmement", vitesse(b.rouler(vx=0.2, duree=1.5)[-1]), ">=", 0.17, "m/s")
