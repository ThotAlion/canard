"""Pilotage manuel d'une pièce à l'autre avec de nombreuses rotations, puis passage direct en exploration
pendant 2 min 30. Deux mesures : le glissement de la
carte pendant l'exploration (elle ne doit plus tourner après le passage) et l'erreur totale depuis le départ, qui comprend
l'effet des rotations à pleine vitesse."""
import math

import numpy as np

from campagne.banc import Banc, Repere, ecart_angle

TITRE = "Passage du pilotage à l'exploration sans décalage de la carte"
MONDE = "appartement"
ACCELERATION = 3
# (vx, vy, wz, durée) : aller-retour dans le séjour, rotations dans les deux sens, décalages
CONDUITE = ((0.46, 0, 0, 2.2), (0, 0, 4.4, 3), (0.2, 0, 0.8, 8), (0, 0.2, 0, 2), (0, 0, -2.2, 4), (0.46, 0, 0, 1.6),
            (0, 0, 1.5, 8), (0.2, 0, -0.6, 8), (-0.2, 0, 0, 2), (0, 0, 1.5, 4))


def run(b: Banc) -> None:
    b.pause(1.5)
    repere = Repere(b.etat())
    glissement = {"pilotage": [], "exploration": []}  # cap estimé - cap vrai, signé
    releves, rotation = {"pilotage": [], "exploration": []}, {"pilotage": [], "exploration": []}

    def relever(phase: str) -> None:
        # À 4,4 rad/s, 10 ms de décalage entre deux lectures font 2,5° : la pose vraie est
        # interpolée entre une lecture avant et une lecture après celle du robot.
        avant, t, e = b.etat(), b.tele(), b.etat()
        p, q = avant["pose"], e["pose"]
        e["pose"] = {"x": (p["x"] + q["x"]) / 2, "y": (p["y"] + q["y"]) / 2,
                     "heading": p["heading"] + ecart_angle(q["heading"], p["heading"]) / 2}
        rotation[phase].append(abs(e["velocity"]["wz"]))
        glissement[phase].append(math.degrees(ecart_angle(t["pose"]["heading"], e["pose"]["heading"])))
        releves[phase].append((e["t"], *repere.erreur(t["pose"], e), *repere.erreur(t["odometry"], e)))

    b.mode("teleop")
    b.note("Pilotage manuel avec de nombreuses rotations")
    for vx, vy, wz, duree in CONDUITE:
        fin = b.etat()["t"] + duree
        while b.etat()["t"] < fin:
            b.commande("cmd_vel", vx=vx, vy=vy, wz=wz)
            relever("pilotage")
            b.pause(0.08)
    b.mode("explore")
    b.note("Passage en exploration")
    debut = b.etat()["t"]
    while b.etat()["t"] - debut < 150:
        relever("exploration")
        b.pause(0.3)
    p, x = (np.array(releves[k]) for k in ("pilotage", "exploration"))
    # Référence : médiane des 5 premières secondes d'exploration.
    g = np.unwrap(np.radians(glissement["exploration"]))
    g = np.abs(np.degrees(g - np.median(g[x[:, 0] - debut < 5])))
    b.mesures = {"glissement_carte_deg": g.max(), "cap_max_pilotage_deg": p[:, 2].max(), "cap_au_passage_deg": x[0, 2], "cap_max_exploration_deg": x[:, 2].max(),
                 "position_max_exploration_m": x[:, 1].max(), "cap_odometrie_seule_max_deg": max(p[:, 4].max(), x[:, 4].max()),
                 "cap_max_pilotage_hors_rotation_rapide_deg": p[np.array(rotation["pilotage"]) < 1.0, 2].max(),
                 "cap_par_30_s_deg": [round(float(x[(x[:, 0] - debut) // 30 == k, 2].max()), 2) for k in range(5)]}
    b.verifier("CTL-014", "Rotation de la carte pendant les 2 min 30 d'exploration", float(g.max()), "<=", 3, "°")
    b.verifier("CTL-014", "Erreur de cap totale depuis le départ, rotations à pleine vitesse comprises", float(max(p[:, 2].max(), x[:, 2].max())), "<=", 6, "°")
    b.verifier("CTL-014", "Erreur de position maximale", float(max(p[:, 1].max(), x[:, 1].max())), "<=", 0.15, "m")
