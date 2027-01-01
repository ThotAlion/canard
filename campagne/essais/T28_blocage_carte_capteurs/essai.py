"""Le programme du RP2040 est figé pendant la marche : le Pi doit s'arrêter, puis le chien de garde matériel
redémarre la carte."""
from campagne.banc import Banc, vitesse

TITRE = "Blocage du programme de la carte capteurs"
MONDE = "banc"
EXCLUSIF = True  # essai court : le redémarrage de la carte émulée charge le processeur


def run(b: Banc) -> None:
    b.mode("teleop")
    b.placer(2, 3)
    b.note("Marche à 0,2 m/s")
    b.rouler(vx=0.2, duree=2)
    t = b.etat()["t"]
    b.defaut(hang=True)
    b.note("Programme du RP2040 figé")
    b.rouler(vx=0.2, duree=0.7)
    fige = vitesse(b.etat())
    b.attendre(lambda: b.evenements("board_reset", t), 3, "redémarrage")
    redemarrage = b.evenements("board_reset", t)[0][0] - t
    b.note("Redémarrage par le chien de garde")
    b.attendre(lambda: b.tele()["sensors"]["age_ms"] < 100 and not b.tele()["sensors"]["faults"]
               and all(s == 0 for _, s in b.tele()["sensors"]["cliff"]), 5, "mesures rétablies")
    reprise = b.etat()["t"] - t
    b.note("Mesures rétablies : l'opérateur relance la marche")
    b.mode("teleop")
    fin = vitesse(b.rouler(vx=0.2, duree=1.5)[-1])
    b.verifier("SAF-013", "Vitesse pendant le blocage", fige, "<=", 0.01, "m/s")
    b.verifier("SAF-013", "Délai de redémarrage", redemarrage, "<=", 1, "s")
    b.verifier("SAF-013", "Délai de rétablissement complet", reprise, "<=", 3, "s")
    b.verifier("SAF-013", "Vitesse après reprise", fin, ">=", 0.17, "m/s")
