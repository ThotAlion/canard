"""La centrale inertielle cesse de répondre pendant l'exploration, puis revient. Le robot doit le signaler et
continuer avec le cap déduit des roues, sans saut de cap ni à la panne ni au retour."""
import math

from campagne.banc import Banc, Repere

TITRE = "Panne de la centrale inertielle en marche"
MONDE = "appartement"


def run(b: Banc) -> None:
    b.pause(1.5)  # le zéro du gyromètre se mesure à l'arrêt
    repere = Repere(b.etat())
    b.mode("explore")
    b.note("Exploration avec la centrale inertielle")
    b.pause(15)
    sauts, delais = [], []

    def basculer(muette: bool, texte: str) -> None:
        avant = repere.erreur(b.tele()["pose"], b.etat())[1]
        debut = b.etat()["t"]
        b.defaut(gyro_dead=muette)
        b.note(texte)
        b.attendre(lambda: b.tele()["sensors"]["gyro"]["ok"] is not muette, 5, texte)
        delais.append(b.etat()["t"] - debut)
        b.pause(0.5)
        sauts.append(abs(repere.erreur(b.tele()["pose"], b.etat())[1] - avant))

    basculer(True, "Centrale muette : cap déduit des roues")
    depart, chemin, avant, erreurs = b.etat()["t"], 0.0, b.etat()["pose"], []
    while b.etat()["t"] - depart < 30:
        b.pause(0.2)
        e = b.etat()
        chemin, avant = chemin + math.dist((e["pose"]["x"], e["pose"]["y"]), (avant["x"], avant["y"])), e["pose"]
        erreurs.append(repere.erreur(b.tele()["pose"], e)[1])
    mode, defauts = b.tele()["mode"], b.tele()["fault"]
    basculer(False, "Centrale rétablie")
    b.pause(5)
    b.mesures = {"sauts_cap_deg": sauts, "delais_s": delais, "chemin_sans_centrale_m": chemin, "cap_max_sans_centrale_deg": max(erreurs)}
    b.verifier("PER-011", "Délai de signalement de la panne", delais[0], "<=", 0.5, "s")
    b.verifier("PER-011", "Délai de remise en service", delais[1], "<=", 3, "s")
    b.verifier("PER-011", "Saut de cap maximal à la panne et au retour", max(sauts), "<=", 2, "°")
    b.verifier("PER-011", "Exploration poursuivie sans centrale", mode if not defauts else defauts, "==", "explore")
    b.verifier("PER-011", "Chemin parcouru sans centrale en 30 s", chemin, ">=", 2, "m")
