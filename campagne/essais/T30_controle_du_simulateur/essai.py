"""Contre-épreuve : le simulateur doit laisser tomber un robot placé au-dessus de la fosse et signaler un choc.
Sans cela, « aucune chute » et « aucun contact » ne prouveraient rien."""
from campagne.banc import Banc

TITRE = "Contre-épreuve : le simulateur détecte chutes et chocs"
MONDE = "banc"


def run(b: Banc) -> None:
    b.placer(3, 3)
    b.note("Robot à plat : ni chute ni choc")
    b.pause(1)
    sain = b.etat()
    b.mode("teleop")
    b.defaut(dead=[0, 1, 2, 3, 4, 5, 6, 7])
    b.note("Télémètres coupés : choc volontaire à 0,1 m/s")
    b.placer(0.3, 3)
    b.rouler(vx=-0.1, duree=3)
    choc = b.etat()
    b.mode("idle")
    b.placer(8.02, 3)
    b.note("Robot à cheval sur le bord de la fosse : il doit basculer")
    b.pause(3)
    chute = b.etat()
    b.verifier("SIM-008", "Fausse chute à plat", sain["fallen"], "==", False)
    b.verifier("SIM-008", "Faux choc à plat", sain["collisions"], "==", 0)
    b.verifier("SIM-008", "Choc volontaire détecté", choc["collisions"], ">=", 1)
    b.verifier("SIM-003", "Bascule dans la fosse", chute["fallen"], "==", True)
    b.verifier("SIM-003", "Altitude finale", chute["pose"]["z"], "<=", -0.5, "m")
