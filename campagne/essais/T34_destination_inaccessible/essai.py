"""Destination de l'autre côté d'un mur : le robot doit finir par renoncer en le disant, sans choc. Puis un
trajet normal est interrompu par le bouton Repos et un autre par l'arrêt d'urgence."""
from campagne.banc import Banc, Repere, suivre_destination, vitesse

TITRE = "Destination inaccessible et annulation"
MONDE = "banc"
ACCELERATION = 2


def run(b: Banc) -> None:
    b.placer(1.0, 1.0, 180)
    b.commande("map_reset")
    b.pause(0.8)
    repere = Repere(b.etat())

    def aller(x: float, y: float) -> int:
        mx, my = repere.carte(x, y)
        return b.commande("goto", x=mx, y=my)

    b.note("Destination derrière le mur")
    aller(-0.8, 1.0)
    b.pause(0.3)
    r = suivre_destination(b, 170)
    r.pop("fin")
    b.mesures = r
    b.pause(0.7)
    b.verifier("CTL-012", "État final", r["etat"], "==", "failed")
    b.verifier("CTL-012", "Raison donnée à l'opérateur", bool(r["message"]), "==", True)
    b.verifier("CTL-012", "Contacts", r["contacts"], "==", 0)
    b.verifier("CTL-012", "Vitesse après abandon", vitesse(b.etat()), "<=", 0.01, "m/s")
    for nom, commande in (("Repos", lambda: b.mode("idle")), ("Arrêt d'urgence", lambda: b.commande("estop"))):
        b.note(f"Trajet interrompu : {nom}")
        aller(3.0, 2.0)
        b.attendre(lambda: vitesse(b.etat()) > 0.1, 8, "départ")
        commande()
        b.pause(1)
        b.verifier("CTL-012", f"Vitesse 1 s après « {nom} »", vitesse(b.etat()), "<=", 0.01, "m/s")
        b.verifier("CTL-012", f"Trajet oublié après « {nom} »", b.tele()["nav"]["state"], "==", "idle")
    b.verifier("SAF-010", "Destination refusée sous arrêt d'urgence (code HTTP)", aller(3.0, 2.0), "==", 409)
