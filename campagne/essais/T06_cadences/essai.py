"""40 s d'exploration : cadence des trames UART, âge des mesures à l'émission, période de la boucle
de commande et facteur temps réel."""
from campagne.banc import Banc

TITRE = "Cadences des capteurs, de l'UART et de la commande"
MONDE = "appartement"
EXCLUSIF = True  # mesures de temps : aucun autre simulateur en parallèle


def run(b: Banc) -> None:
    b.pause(10)  # la statistique de la boucle porte sur 10 s
    b.mode("explore")
    b.note("Exploration, relevé des cadences")
    debut = b.etat()
    boucles = []
    for _ in range(40):
        b.pause(1)
        b.etat()
        boucles.append(b.tele()["loop"])
    fin, tele = b.etat(), b.tele()["sensors"]
    age = fin["board"]["age"]
    cadence = (fin["board"]["frames"] - debut["board"]["frames"]) / (fin["t"] - debut["t"])
    moyenne = sum(p["mean_ms"] for p in boucles) / len(boucles)
    b.mesures = {"age_max_ms": age, "trames_par_s": cadence, "boucle_max_ms": max(p["max_ms"] for p in boucles),
                 "trames_perdues": tele["lost"], "erreurs_crc": tele["crc_errors"]}
    b.verifier("PER-003", "Âge maximal d'une mesure de couronne", max(age[:8]), "<=", 60, "ms")
    b.verifier("PER-006", "Âge maximal d'une mesure de sol", max(age[8:]), "<=", 25, "ms")
    b.verifier("INT-004", "Cadence des trames, minimum", cadence, ">=", 47.5, "Hz")
    b.verifier("INT-004", "Cadence des trames, maximum", cadence, "<=", 52.5, "Hz")
    b.verifier("CTL-005", "Écart de la période moyenne à 20 ms", abs(moyenne - 20), "<=", 1, "ms")
    b.verifier("CTL-005", "99e centile de la période, au pire", max(p["p99_ms"] for p in boucles), "<=", 30, "ms")
    b.verifier("SIM-007", "Facteur temps réel moyen", b.temps_reel[0], ">=", 0.95)
