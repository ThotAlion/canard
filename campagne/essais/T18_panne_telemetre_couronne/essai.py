"""Le télémètre avant est en panne : la vitesse vers l'avant est limitée, pas vers l'arrière."""
from campagne.banc import Banc, vitesse

TITRE = "Panne d'un télémètre de couronne"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    b.placer(2, 3)
    b.note("Marche avant à 0,46 m/s")
    normale = vitesse(b.rouler(vx=0.46, duree=2)[-1])
    b.defaut(dead=[0])
    b.note("Télémètre avant en panne : 0,10 m/s au plus")
    b.rouler(vx=0.46, duree=1)
    avant = max(vitesse(e) for e in b.rouler(vx=0.46, duree=2))
    b.note("Marche arrière : vitesse normale")
    arriere = vitesse(b.rouler(vx=-0.46, duree=2.5)[-1])
    b.arreter()
    b.mesures = {"vitesse_normale": normale}
    b.verifier("SAF-005", "Vitesse maximale vers le secteur en panne", avant, "<=", 0.105, "m/s")
    b.verifier("SAF-005", "Vitesse dans l'autre sens (0,40 m/s au plus hors marche avant)", arriere, ">=", 0.38, "m/s")
