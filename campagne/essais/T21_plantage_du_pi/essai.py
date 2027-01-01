"""En pleine marche, le programme du Raspberry Pi est figé, puis tué : la carte capteurs doit couper les moteurs."""
from campagne.banc import Banc, vitesse

TITRE = "Blocage puis arrêt brutal du programme du Pi"
MONDE = "appartement"
EXCLUSIF = True  # essai court : relancer le programme charge le processeur


def run(b: Banc) -> None:
    delais = {}
    for action, texte in (("suspend", "programme figé"), ("kill", "programme tué")):
        b.placer(1.2, 3.0)
        b.mode("explore")
        b.note("Exploration")
        b.pause(2)
        depart = b.etat()
        t = b.programme(action)
        b.note(f"Raspberry Pi : {texte}")
        b.attendre(lambda: not b.etat()["motor_en"], 3, "coupure des moteurs")
        delais[action] = [e[0] - t for e in b.evenements("motor_en", t) if e[2] == 0][0] * 1000
        b.pause(0.7)
        fin = b.etat()
        b.verifier("SAF-008", f"Vitesse avant l'incident ({texte})", vitesse(depart), ">=", 0.1, "m/s")
        b.verifier("SAF-009" if action == "suspend" else "SAF-008", f"Délai de coupure ({texte})", delais[action], "<=", 300, "ms")
        b.verifier("SAF-008", f"Vitesse finale ({texte})", vitesse(fin), "<=", 0.01, "m/s")
        if action == "suspend":
            b.programme("resume")
            b.attendre(lambda: b.tele()["motors_ready"], 6, "reprise")
            b.mode("idle")
    b.note("Relance automatique du programme")
    b.attendre(lambda: b.tele()["sensors"] is not None, 10, "relance du programme")
    b.pause(1)
    b.mesures = {"delais_ms": delais}
    b.verifier("CTL-002", "Mode après relance", b.tele()["mode"], "==", "idle")
    b.verifier("INT-006", "MOTOR_EN après relance", b.etat()["motor_en"], "==", False)
