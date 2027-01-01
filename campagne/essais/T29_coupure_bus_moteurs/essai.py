"""Le bus Dynamixel est débranché pendant la marche, moteurs toujours alimentés : le chien de garde de bus
des XL-330 doit les arrêter."""
from campagne.banc import Banc, vitesse

TITRE = "Coupure du bus des moteurs"
MONDE = "banc"


def run(b: Banc) -> None:
    delais = []
    for essai in range(3):
        b.placer(2, 3)
        b.mode("teleop")
        b.note(f"Essai {essai + 1} : marche à 0,46 m/s")
        b.rouler(vx=0.46, duree=1.8)
        t = b.etat()["t"]
        b.defaut(servo_bus_cut=True)
        b.note(f"Essai {essai + 1} : bus moteurs débranché")
        b.pause(1)
        arrets = [e[0] - t for e in b.evenements("wheels_goal", t) if e[2] == 0]
        delais.append(arrets[0] * 1000 if arrets else 9999)
        fin, defaut = vitesse(b.etat()), b.tele()["fault"]
        b.defaut(servo_bus_cut=False)
        b.pause(0.3)
    b.mesures = {"delais_ms": delais}
    b.verifier("SAF-015", "Délai maximal d'arrêt des moteurs", max(delais), "<=", 150, "ms")
    b.verifier("SAF-015", "Vitesse 1 s après la coupure", fin, "<=", 0.01, "m/s")
    b.verifier("SAF-015", "Défaut signalé par le robot", defaut, "==", "moteur muet")
