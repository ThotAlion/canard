"""Un des deux capteurs de sol avant cesse de répondre pendant la marche : la panne doit être traitée comme un trou."""
from campagne.banc import Banc, vitesse

TITRE = "Panne d'un capteur de sol en marche"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    b.placer(2, 3)
    b.note("Marche normale à 0,2 m/s")
    b.rouler(vx=0.2, duree=2)
    debut = b.etat()["t"]
    b.defaut(dead=[8])
    b.note("Capteur de sol avant gauche en panne")
    b.rouler(vx=0.2, duree=1.5)
    arrets = [e[0] - debut for e in b.evenements("wheels_goal", debut) if e[2] == 0]
    s = b.tele()
    signale, immobile = bool(s["sensors"]["cliffs"] & 1), vitesse(b.etat())
    b.note("Capteur rétabli : la marche reprend")
    b.defaut(dead=[])
    b.pause(1.5)
    reprise = vitesse(b.rouler(vx=0.2, duree=1.5)[-1])
    b.mesures = {"delai_arret_ms": round(arrets[0] * 1000) if arrets else None}
    b.verifier("PER-007", "Panne signalée comme un trou", signale, "==", True)
    b.verifier("PER-007", "Vitesse après la panne", immobile, "<=", 0.01, "m/s")
    b.verifier("PER-007", "Vitesse après rétablissement", reprise, ">=", 0.17, "m/s")
