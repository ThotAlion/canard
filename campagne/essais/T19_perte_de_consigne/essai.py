"""L'opérateur cesse d'émettre pendant la marche à 0,46 m/s."""
from campagne.banc import Banc, vitesse

TITRE = "Arrêt sans nouvelle consigne"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    delais = []
    for essai in range(5):
        b.placer(2, 3)
        b.note(f"Essai {essai + 1} : marche à 0,46 m/s")
        dernier = b.rouler(vx=0.46, duree=1.8)[-1]
        b.note(f"Essai {essai + 1} : plus aucune consigne")
        b.attendre(lambda: vitesse(b.etat()) < 0.01, 3, "arrêt")
        delais.append(b.etat()["t"] - dernier["t"])
        b.pause(0.3)
    b.mesures = {"delais_s": delais}
    b.verifier("SAF-006", "Délai maximal jusqu'à l'immobilité", max(delais), "<=", 0.7, "s")
