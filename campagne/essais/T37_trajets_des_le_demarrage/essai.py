"""Destinations données dès la mise en route, sur une carte vide. Le robot ne doit ni croire à un choc quand il
accélère, ni inscrire sur sa carte des obstacles qui n'existent pas et lui barreraient le passage."""
import math

from campagne.banc import Banc, Repere, obstacles_carte, suivre_destination

TITRE = "Trajets dès le démarrage, sans faux obstacle"
MONDE = "appartement"
BUTS = ((4.3, 3.1), (2.5, 3.1), (1.2, 3.0), (4.3, 3.1), (6.0, 3.1), (4.0, 3.1), (2.5, 3.1))


def run(b: Banc) -> None:
    repere = Repere(b.etat())
    trajets, caps = [], []
    for k, but in enumerate(BUTS):
        x, y = repere.carte(*but)
        b.note(f"Destination {k + 1} sur {len(BUTS)}")
        b.commande("goto", x=x, y=y)
        r = suivre_destination(b, 40)
        fin = r.pop("fin")
        caps.append(repere.erreur(b.tele()["pose"], fin)[1])
        trajets.append(r | {"erreur_m": math.dist(but, (fin["pose"]["x"], fin["pose"]["y"]))})
    ecarts = obstacles_carte(b, MONDE, repere)
    b.mesures = {"trajets": trajets, "cap_deg": caps, "ecart_max_m": float(ecarts.max()), "cases_obstacle": len(ecarts)}
    b.verifier("CTL-009", "Destinations atteintes sur 7", sum(r["etat"] == "arrived" for r in trajets), "==", 7)
    b.verifier("SAF-014", "Faux chocs suivis d'un recul", sum(r["reculs"] for r in trajets), "==", 0)
    b.verifier("CTL-008", "Cases « obstacle » à plus de 0,25 m de tout obstacle réel", int((ecarts > 0.25).sum()), "==", 0)
    b.verifier("CTL-014", "Erreur de cap maximale à l'arrivée", max(caps), "<=", 3, "°")
    b.verifier("CTL-009", "Contacts", sum(r["contacts"] for r in trajets), "==", 0)
