"""Une roue est 1 % plus petite que prévu, ce qui fausse l'odométrie. Le robot construit sa carte en explorant
pendant 4 min, sans étalonnage. On compare alors au monde vrai la pose recalée sur la carte, l'odométrie seule et la position des obstacles de la carte."""
import base64
import math

import numpy as np

from campagne.banc import Banc, Repere, obstacles_carte

TITRE = "Carte et localisation (SLAM) avec une odométrie faussée"
MONDE = "appartement"
ACCELERATION = 4
DUREE = 240
EXCLUSIF = True


def run(b: Banc) -> None:
    from playwright.sync_api import sync_playwright

    from campagne.banc import navigateur
    b.defaut(servo={"id": 1, "scale": 1.01})
    b.pause(1.5)
    depart = b.etat()
    repere = Repere(depart)
    b.mode("explore")
    b.note("Construction de la carte, avec une roue usée de 1 %")
    slam, odometrie = [], []
    while (e := b.etat())["t"] - depart["t"] < DUREE and not e["fallen"]:
        t = b.tele()
        slam.append(repere.erreur(t["pose"], e))
        odometrie.append(repere.erreur(t["odometry"], e))
        b.pause(0.5)
    b.mode("idle")
    b.note("Contrôle de la carte")
    b.pause(1)
    carte = b.robot.get("/api/map")
    cases = np.frombuffer(base64.b64decode(carte["cells"]), np.uint8).reshape(carte["height"], carte["width"])
    with sync_playwright() as p:
        chrome = navigateur(p)
        page = chrome.new_page(viewport={"width": 1280, "height": 1000})
        page.goto(b.url, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        affichee = page.evaluate("map && map.width * map.height")
        page.locator("#map").screenshot(path=str(b.dossier / "carte.png"))
        chrome.close()
    ecarts, r = obstacles_carte(b, MONDE, repere), carte["resolution"]
    b.mesures = {"slam_mediane_m_deg": np.median(slam, axis=0).tolist(), "slam_max_m_deg": np.max(slam, axis=0).tolist(), "slam_final": slam[-1],
                 "odometrie_seule_max_m_deg": np.max(odometrie, axis=0).tolist(), "odometrie_seule_finale": odometrie[-1],
                 "recalages": carte["matches"], "zero_gyro_deg_s": math.degrees(b.tele()["sensors"]["gyro"]["bias"]), "surface_libre_m2": float((cases == 1).sum() * r * r), "cases_obstacle": len(ecarts)}
    b.verifier("CTL-008", "Erreur de position maximale", float(np.max(slam, axis=0)[0]), "<=", 0.25, "m")
    b.verifier("CTL-008", "Erreur de cap maximale", float(np.max(slam, axis=0)[1]), "<=", 4, "°")
    b.verifier("CTL-008", "Cases « obstacle » à 0,15 m au plus d'un obstacle réel", float((ecarts <= 0.15).mean() * 100), ">=", 90, "%")
    b.verifier("IHM-008", "Cases de la carte affichées par la page", affichee, ">=", 1000)
