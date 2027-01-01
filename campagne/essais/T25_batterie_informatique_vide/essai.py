"""La batterie informatique devient faible, puis vide, pendant une exploration. La commande d'extinction du
système est vérifiée par test unitaire."""
from campagne.banc import Banc, vitesse

TITRE = "Batterie informatique faible puis vide"
MONDE = "appartement"


def run(b: Banc) -> None:
    b.mode("explore")
    b.note("Exploration, batterie informatique pleine")
    b.pause(2)
    e, t = b.etat(), b.tele()
    vraie = e["batteries"]["it"]["voltage"]
    erreur = abs(t["batteries"]["it"]["voltage"] - vraie) / vraie * 100
    b.batterie(it=0.05)
    b.note("Batterie informatique faible : alerte attendue")
    b.pause(2)
    faible = b.tele()
    b.batterie(it=0.02)
    t0 = b.etat()["t"]
    b.note("Batterie informatique vide : arrêt attendu")
    b.pause(3.5)
    coupures = [x[0] - t0 for x in b.evenements("motor_en", t0) if x[2] == 0]
    b.mesures = {"defaut": b.tele()["fault"]}
    b.verifier("ENE-005", "Erreur de tension", erreur, "<=", 2, "%")
    b.verifier("ENE-006", "Alerte de batterie faible", faible["batteries"]["it"]["low"], "==", True)
    b.verifier("ENE-006", "Mode conservé sous alerte", faible["mode"], "==", "explore")
    b.verifier("ENE-007", "Délai avant arrêt", coupures[0] if coupures else 99, "<=", 3, "s")
    b.verifier("ENE-007", "Vitesse finale", vitesse(b.etat()), "<=", 0.01, "m/s")
    b.verifier("ENE-007", "Remise en marche refusée (code HTTP)", b.commande("mode", mode="explore"), "==", 409)
