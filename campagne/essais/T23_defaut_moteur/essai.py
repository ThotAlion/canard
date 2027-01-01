"""Surchauffe simulée d'un moteur (65 °C), puis surcharge signalée par un autre, pendant la marche."""
from campagne.banc import Banc, vitesse

TITRE = "Surchauffe et surcharge d'un moteur"
MONDE = "banc"


def run(b: Banc) -> None:
    for defaut, texte, attendu in (({"id": 2, "temperature": 65}, "Moteur 2 à 65 °C", "surchauffe moteur"),
                                   ({"id": 1, "error": 0x20}, "Moteur 1 en surcharge", "défaut matériel moteur")):
        b.placer(2, 3)
        b.mode("teleop")
        b.note("Marche à 0,2 m/s")
        b.rouler(vx=0.2, duree=1.5)
        b.defaut(servo=defaut)
        b.note(texte)
        b.pause(1)
        t, e = b.tele(), b.etat()
        b.verifier("SAF-011", f"{texte} : défaut signalé", t["fault"], "==", attendu)
        b.verifier("SAF-011", f"{texte} : moteurs alimentés", e["motor_en"], "==", False)
        b.verifier("SAF-011", f"{texte} : vitesse", vitesse(e), "<=", 0.01, "m/s")
        b.defaut(servo={"id": defaut["id"]})
