"""En exploration, le robot part droit vers une chaussure de 90 mm de haut, sous les faisceaux des télémètres."""
from campagne.banc import Banc

TITRE = "Blocage contre un objet non vu"
MONDE = "appartement"


def run(b: Banc) -> None:
    delais, touches = [], 0
    for essai, x in enumerate((3.42, 3.48, 3.55)):
        b.mode("idle")
        b.placer(x, 2.85, -90)
        b.mode("explore")
        b.note(f"Essai {essai + 1} : exploration vers la chaussure")
        debut = b.etat()["t"]
        contact = None
        while (e := b.etat())["t"] - debut < 6:
            contact = contact or next((c[0] for c in b.evenements("contact", debut) if c[2]["object"] == "shoe"), None)
            if contact and b.tele()["explore_state"] == "backoff":
                delais.append(b.etat()["t"] - contact)
                b.note(f"Essai {essai + 1} : blocage détecté, recul")
                b.pause(2)
                break
            b.pause(0.03)
        touches += contact is not None
    b.mesures = {"delais_s": delais}
    b.verifier("SAF-014", "Essais avec contact sur 3", touches, "==", 3)
    b.verifier("SAF-014", "Reculs engagés sur 3", len(delais), "==", 3)
    b.verifier("SAF-014", "Délai maximal entre contact et recul", max(delais, default=99), "<=", 1, "s")
