"""La destination est derrière une fosse de 1,5 x 1,6 m absente de la carte. Le robot doit la découvrir avec ses
capteurs de sol, l'inscrire sur la carte, recalculer son trajet et la contourner."""
import math

from campagne.banc import Banc, Repere, suivre_destination

TITRE = "Contournement d'une fosse inconnue"
MONDE = "banc"
BUT = (9.75, 3.0)


def run(b: Banc) -> None:
    b.placer(7.0, 3.0)
    b.commande("map_reset")
    b.pause(0.8)
    repere = Repere(b.etat())
    b.note("Destination derrière la fosse")
    x, y = repere.carte(*BUT)
    b.verifier("CTL-009", "Destination acceptée (code HTTP)", b.commande("goto", x=x, y=y), "==", 200)
    b.pause(0.3)
    r = suivre_destination(b, 150)
    fin = r.pop("fin")
    b.mesures = r
    b.verifier("CTL-012", "État final", r["etat"], "==", "arrived")
    b.verifier("CTL-012", "Distance au but", math.dist(BUT, (fin["pose"]["x"], fin["pose"]["y"])), "<=", 0.10, "m")
    b.verifier("CTL-012", "Détections de la fosse suivies d'un recul", r["reculs"], ">=", 1)
    b.verifier("CTL-012", "Chutes", int(fin["fallen"]), "==", 0)
    b.verifier("CTL-012", "Contacts", r["contacts"], "==", 0)
