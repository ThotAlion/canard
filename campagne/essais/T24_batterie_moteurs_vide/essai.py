"""La batterie moteurs passe de pleine à faible, puis à vide, pendant la marche."""
from campagne.banc import Banc, vitesse

TITRE = "Batterie moteurs faible puis vide"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    erreurs = []
    b.placer(2, 3)
    for charge in (1.0, 0.5, 0.2):
        b.batterie(motor=charge)
        b.note(f"Batterie moteurs à {charge:.0%}")
        b.rouler(vx=0.1 if charge != 0.5 else -0.1, duree=1.5)
        vraie = b.etat()["batteries"]["motor"]["voltage"]
        erreurs.append(abs(b.tele()["batteries"]["motor"]["voltage"] - vraie) / vraie * 100)
    b.batterie(motor=0.05)
    b.note("Batterie moteurs faible : alerte attendue")
    marche = vitesse(b.rouler(vx=0.15, duree=1.5)[-1])
    faible = b.tele()
    b.batterie(motor=0.02)
    t = b.etat()["t"]
    b.note("Batterie moteurs vide : arrêt attendu après 2 s")
    b.rouler(vx=0.15, duree=3.5)
    coupures = [e[0] - t for e in b.evenements("motor_en", t) if e[2] == 0]
    refus = b.commande("mode", mode="teleop")
    b.mesures = {"erreurs_tension_pct": erreurs, "defaut": b.tele()["fault"]}
    b.verifier("ENE-005", "Erreur maximale de tension", max(erreurs), "<=", 2, "%")
    b.verifier("ENE-006", "Alerte de batterie faible", faible["batteries"]["motor"]["low"], "==", True)
    b.verifier("ENE-006", "Le robot roule encore", marche, ">=", 0.12, "m/s")
    b.verifier("SAF-012", "Délai avant arrêt, minimum", coupures[0] if coupures else 0, ">=", 2, "s")
    b.verifier("SAF-012", "Délai avant arrêt, maximum", coupures[0] if coupures else 99, "<=", 3, "s")
    b.verifier("SAF-012", "Remise en marche refusée (code HTTP)", refus, "==", 409)
    b.batterie(motor=1)
    b.pause(0.5)
    b.note("Batterie rechargée")
    b.mode("teleop")
    b.verifier("SAF-012", "Vitesse après recharge", vitesse(b.rouler(vx=0.2, duree=1.5)[-1]), ">=", 0.17, "m/s")
