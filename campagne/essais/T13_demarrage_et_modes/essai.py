"""Après démarrage, le robot reste au repos moteurs coupés et refuse les consignes ; puis passage par
chaque mode."""
import math

from campagne.banc import Banc, deplacement

TITRE = "Démarrage au repos et changements de mode"
MONDE = "appartement"


def run(b: Banc) -> None:
    b.note("Après démarrage : repos attendu")
    depart, t = b.etat(), b.tele()
    refus = b.commande("cmd_vel", vx=0.2)
    b.pause(4)
    fin = b.etat()
    b.verifier("CTL-002", "Mode au démarrage", t["mode"], "==", "idle")
    b.verifier("CTL-002", "Moteurs alimentés au démarrage", fin["motor_en"], "==", False)
    b.verifier("CTL-002", "Déplacement au démarrage", math.hypot(*deplacement(depart, fin)) * 1000, "<=", 1, "mm")
    b.verifier("CTL-002", "Consigne au repos (code HTTP)", refus, "==", 409)
    b.mode("teleop")
    b.note("Mode teleop")
    avance = math.hypot(*deplacement(fin, b.rouler(vx=0.2, duree=2)[-1]))
    b.mode("explore")
    b.note("Mode explore")
    b.pause(3)
    explore = b.tele()["mode"]
    b.mode("idle")
    b.note("Retour au mode idle : moteurs coupés")
    b.pause(1)
    b.verifier("CTL-001", "Déplacement en teleop", avance, ">=", 0.2, "m")
    b.verifier("CTL-001", "Passage direct en explore", explore, "==", "explore")
    b.verifier("CTL-001", "Moteurs alimentés de retour en idle", b.etat()["motor_en"], "==", False)
    b.verifier("CTL-001", "Mode inconnu refusé (code HTTP)", b.commande("mode", mode="vol"), "==", 400)
