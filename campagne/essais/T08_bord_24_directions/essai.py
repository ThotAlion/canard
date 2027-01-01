"""Course à 0,46 m/s vers une fosse de 1,2 m, robot orienté tous les 15°. On relève la distance restante
entre la roue la plus avancée et le bord, et le délai entre la mesure du trou et l'ordre d'arrêt."""
from campagne.banc import Banc, marge_roue

TITRE = "Arrêt au bord d'un trou sous 24 orientations"
MONDE = "banc"


def run(b: Banc) -> None:
    b.mode("teleop")
    marges, delais, chutes, arrets = {}, {}, 0, 0
    for cap in range(0, 360, 15):
        b.placer(7.45, 3.0, cap)
        b.note(f"Fosse à 0,46 m/s, robot orienté à {cap}°")
        debut = b.etat()["t"]
        b.rouler_monde(0, 0.46, cap, duree=2.4)
        fin = b.etat()
        chutes += fin["fallen"]
        marges[cap] = round(marge_roue(fin, 8.0) * 1000, 1)
        trous = b.evenements("hole_measured", debut)
        ordres = [e for e in b.evenements("wheels_goal", trous[0][0]) if e[2] == 0] if trous else []
        if ordres:
            arrets += 1
            delais[cap] = round((ordres[0][0] - trous[0][0]) * 1000, 1)
    b.mesures = {"marge_roue_mm": marges, "delai_ms": delais}
    b.verifier("SAF-001", "Chutes", chutes, "==", 0)
    b.verifier("SAF-001", "Marge minimale entre roue et bord", min(marges.values()), ">=", 0, "mm")
    b.verifier("PER-005", "Orientations détectées sur 24", arrets, "==", 24)
    b.verifier("SAF-003", "Délai maximal entre mesure et ordre d'arrêt", max(delais.values(), default=999), "<=", 60, "ms")
