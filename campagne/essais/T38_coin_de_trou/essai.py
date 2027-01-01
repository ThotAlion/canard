"""Le robot longe une fosse en biais (20°), tête en avant, et aborde son coin. On relève de combien une roue dépasse
le bord, pour quatre passages plus ou moins près du coin, à la vitesse d'exploration et à la vitesse maximale."""
import math

from campagne.banc import Banc

TITRE = "Arrêt au coin d'un trou"
MONDE = "banc"
COIN = (8.0, 3.8)  # la fosse s'étend vers +x et -y
CAP = -20


def depassement(e: dict) -> float:
    """Distance (mm) dont la roue la plus engagée dépasse le bord ; négative si toutes sont sur le sol."""
    p, pires = e["pose"], []
    for angle in (60, 180, 300):
        a = p["heading"] + math.radians(angle)
        pires.append(min(p["x"] + 0.09 * math.cos(a) - COIN[0], COIN[1] - p["y"] - 0.09 * math.sin(a)))
    return max(pires) * 1000


def run(b: Banc) -> None:
    b.mode("teleop")
    a, resultats, chutes = math.radians(CAP), {}, 0
    for v in (0.20, 0.46):
        for ecart in (0.040, 0.055, 0.070, 0.085):
            b.placer(COIN[0] - 0.42 * math.cos(a), COIN[1] + ecart - 0.42 * math.sin(a), CAP)
            b.note(f"Coin de la fosse à {v:.2f} m/s, centre du robot à {ecart * 1000:.0f} mm du bord".replace(".", ","))
            etats = b.rouler_monde(CAP, v, CAP, duree=0.42 / v + 0.6)
            fin = b.arreter(0.3)
            chutes += fin["fallen"]
            resultats[f"{v} m/s, {ecart * 1000:.0f} mm"] = round(max(map(depassement, [*etats, fin])), 1)
    b.mesures = {"depassement_mm": resultats}
    b.verifier("SAF-001", "Chutes d'une roue sur 8 passages", chutes, "==", 0)
    b.verifier("SAF-001", "Dépassement maximal d'une roue au-delà du bord", max(resultats.values()), "<=", 0, "mm")
