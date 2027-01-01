"""Exploration autonome de 10 min dans l'appartement. Un contact compte comme une faute si l'objet était
visible des télémètres : 100 mm de large au moins et présent à la hauteur des faisceaux (105 mm)."""
import math

from campagne.banc import Banc, deplacement

TITRE = "Exploration autonome de 10 minutes"
MONDE = "appartement"
ACCELERATION = 4
DUREE = 600


def run(b: Banc) -> None:
    b.mode("explore")
    b.note("Exploration autonome")
    debut = avant = b.etat()
    chemin, cases = 0.0, set()
    while avant["t"] - debut["t"] < DUREE and not avant["fallen"]:
        b.pause(0.2)
        e = b.etat()
        chemin, avant = chemin + math.hypot(*deplacement(avant, e)), e
        cases.add((int(e["pose"]["x"] * 2), int(e["pose"]["y"] * 2)))
    contacts = [e[2] | {"t": round(e[0], 1)} for e in b.evenements("contact", debut["t"])]
    visibles = [c for c in contacts if c["width"] >= 0.10 and c["bottom"] <= 0.105 <= c["top"]]
    b.mesures = {"chemin_m": round(chemin, 1), "cases_de_50_cm_visitees": len(cases), "contacts": contacts,
                 "contacts_visibles": visibles}
    b.verifier("CTL-004", "Durée effectuée", avant["t"] - debut["t"], ">=", DUREE, "s")
    b.verifier("CTL-004", "Mode à la fin", b.tele()["mode"], "==", "explore")
    b.verifier("CTL-004", "Chutes", int(avant["fallen"]), "==", 0)
    b.verifier("CTL-004", "Contacts avec un obstacle visible", len(visibles), "==", 0)
