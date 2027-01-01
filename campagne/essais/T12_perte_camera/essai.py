"""La caméra gauche est débranchée puis rebranchée pendant une exploration."""
import math

from campagne.banc import Banc, deplacement

TITRE = "Perte et retour d'une caméra en marche"
MONDE = "appartement"


def run(b: Banc) -> None:
    b.mode("explore")
    b.note("Exploration avec les deux caméras")
    b.attendre(lambda: all(c["online"] for c in b.tele()["cameras"].values()), 5, "caméras en ligne")
    b.pause(2)
    b.defaut(cameras_off=["left"])
    b.note("Caméra gauche débranchée")
    b.attendre(lambda: not b.tele()["cameras"]["left"]["online"], 5, "perte signalée")
    chemin, avant = 0.0, b.etat()
    for _ in range(50):
        b.pause(0.1)
        e = b.etat()
        chemin, avant = chemin + math.hypot(*deplacement(avant, e)), e
    t = b.tele()
    b.defaut(cameras_off=[])
    b.note("Caméra gauche rebranchée")
    delai = b.attendre(lambda: b.tele()["cameras"]["left"]["online"], 8, "retour de la caméra")
    b.pause(1)
    b.mesures = {"chemin_sans_camera_m": chemin, "delai_retour_s": delai}
    b.verifier("PER-010", "Caméra droite toujours en ligne", t["cameras"]["right"]["online"], "==", True)
    b.verifier("PER-010", "Mode conservé", t["mode"], "==", "explore")
    b.verifier("PER-010", "Distance parcourue sans la caméra", chemin, ">=", 0.2, "m")
    b.verifier("PER-010", "Délai de reprise", delai, "<=", 5, "s")
