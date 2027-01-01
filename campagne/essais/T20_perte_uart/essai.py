"""La liaison entre le Raspberry Pi et la carte capteurs est débranchée pendant la marche."""
from campagne.banc import Banc, vitesse

TITRE = "Coupure de l'UART en marche"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    delais = []
    for essai in range(3):
        b.placer(2, 3)
        b.note(f"Essai {essai + 1} : marche à 0,46 m/s")
        b.rouler(vx=0.46, duree=1.8)
        debut = b.etat()["t"]
        b.defaut(uart_cut=True)
        b.note(f"Essai {essai + 1} : UART débranché")
        fin = b.rouler(vx=0.46, duree=1.2)[-1]
        arrets = [e[0] - debut for e in b.evenements("wheels_goal", debut) if e[2] == 0]
        delais.append(arrets[0] * 1000 if arrets else 9999)
        immobile, moteurs = vitesse(fin), fin["motor_en"]
        b.defaut(uart_cut=False)
        b.note(f"Essai {essai + 1} : UART rebranché")
        b.pause(0.5)
        b.mode("teleop")  # la reprise demande une action de l'opérateur
    b.mesures = {"delais_ms": delais}
    b.verifier("SAF-007", "Délai maximal d'arrêt", max(delais), "<=", 300, "ms")
    b.verifier("SAF-007", "Vitesse 1,2 s après la coupure", immobile, "<=", 0.01, "m/s")
    b.verifier("SAF-008", "Moteurs alimentés sans battement de cœur", moteurs, "==", False)
