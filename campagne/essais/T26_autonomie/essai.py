"""Consommation relevée pendant 2 min d'exploration, puis décharge calculée jusqu'à 80 % à cette puissance.
Ce n'est pas un essai de 6 h : le résultat dépend des hypothèses de consommation de sim/battery.py."""
from campagne.banc import Banc
from sim.battery import CONVERTER_EFFICIENCY, it_load, it_pack, motor_pack

TITRE = "Autonomie des deux batteries (extrapolée)"
MONDE = "appartement"


def run(b: Banc) -> None:
    b.mode("explore")
    b.note("Exploration continue : relevé des consommations")
    debut = b.etat()
    while (fin := b.etat())["t"] - debut["t"] < 120:
        b.pause(0.5)
    heures = (fin["t"] - debut["t"]) / 3600
    puissance = {n: (fin["batteries"][n]["energy"] - debut["batteries"][n]["energy"]) / heures for n in ("motor", "it")}
    moteurs = motor_pack().endurance(puissance["motor"] * CONVERTER_EFFICIENCY)
    informatique = it_pack().endurance(puissance["it"] * CONVERTER_EFFICIENCY)
    pire = it_pack().endurance(it_load(pi=6.2))
    b.mesures = {"puissance_batterie_W": puissance, "autonomie_moteurs_h": moteurs,
                 "autonomie_informatique_h": informatique, "autonomie_informatique_pi_pleine_charge_h": pire}
    b.verifier("ENE-003", "Autonomie moteurs à 80 % de décharge", moteurs, ">=", 6, "h")
    b.verifier("ENE-004", "Autonomie informatique à 80 % de décharge", informatique, ">=", 6, "h")
    b.verifier("ENE-004", "Idem, Raspberry Pi à pleine charge (6,2 W)", pire, ">=", 6, "h")
