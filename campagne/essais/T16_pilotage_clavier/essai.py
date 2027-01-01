"""Un vrai navigateur ouvre la page du robot, clique sur « Pilotage » et appuie sur les touches du clavier :
flèches, puis Z, S, Q, D, A et E d'un clavier AZERTY."""
import math
import time

from playwright.sync_api import sync_playwright

from campagne.banc import Banc, deplacement, ecart_angle, navigateur, vitesse

TITRE = "Pilotage web au clavier"
MONDE = "banc"
EXCLUSIF = True  # navigateur et simulateur se disputent le processeur
# Code physique, nom AZERTY, translation attendue (repère robot), rotation attendue
TOUCHES = (("ArrowUp", "↑", 1, 0, 0), ("ArrowDown", "↓", -1, 0, 0), ("ArrowLeft", "←", 0, 0, 1), ("ArrowRight", "→", 0, 0, -1),
           ("KeyW", "Z", 1, 0, 0), ("KeyS", "S", -1, 0, 0), ("KeyA", "Q", 0, 0, 1), ("KeyD", "D", 0, 0, -1),
           ("KeyQ", "A", 0, 1, 0), ("KeyE", "E", 0, -1, 0))
SENS = {(1, 0, 0): "avancer", (-1, 0, 0): "reculer", (0, 0, 1): "tourner sur place à gauche",
        (0, 0, -1): "tourner sur place à droite", (0, 1, 0): "se décaler à gauche", (0, -1, 0): "se décaler à droite"}


def run(b: Banc) -> None:
    with sync_playwright() as p:
        chrome = navigateur(p)
        page = chrome.new_page(viewport={"width": 1280, "height": 860})
        messages, erreurs = [], []
        page.on("websocket", lambda ws: ws.on("framereceived", lambda _: messages.append(time.monotonic())))
        page.on("pageerror", lambda e: erreurs.append(str(e)))
        b.verifier("IHM-001", "Page servie (code HTTP)", page.goto(b.url, wait_until="domcontentloaded").status, "==", 200)
        b.placer(3, 3)
        page.get_by_role("button", name="Pilotage").click()
        b.attendre(lambda: b.tele()["motors_ready"], 5, "moteurs prêts")
        justes, arrets, details = 0, [], {}
        for code, nom, vx, vy, wz in TOUCHES:
            b.placer(3, 3, 30)
            b.note(f"Touche {nom} : {SENS[vx, vy, wz]}")
            depart = b.etat()
            page.keyboard.down(code)
            page.wait_for_timeout(1200)
            fin = b.etat()
            if code == "ArrowUp":
                page.screenshot(path=str(b.dossier / "page_pilotage.png"))
            page.keyboard.up(code)
            page.wait_for_timeout(700)
            arrets.append(vitesse(b.etat()) + 0.12 * abs(b.etat()["velocity"]["wz"]))
            dx, dy = deplacement(depart, fin)
            cap = depart["pose"]["heading"]
            avant, gauche = dx * math.cos(cap) + dy * math.sin(cap), -dx * math.sin(cap) + dy * math.cos(cap)
            tour = ecart_angle(fin["pose"]["heading"], cap)
            details[nom] = [round(avant, 3), round(gauche, 3), round(math.degrees(tour), 1)]
            if wz:
                justes += tour * wz > 0.8 and math.hypot(dx, dy) < 0.05
            else:
                justes += avant * vx + gauche * vy > 0.2 and abs(avant * vy) + abs(gauche * vx) < 0.05 and abs(tour) < 0.17
        b.mesures = {"vitesse_apres_relachement": arrets, "erreurs_page": erreurs,
                     "avant_m__gauche_m__rotation_deg": details}
        b.verifier("IHM-007", "Touches donnant le bon mouvement sur 10", justes, "==", 10)
        b.verifier("IHM-007", "Vitesse maximale après relâchement", max(arrets), "<=", 0.01, "m/s")
        b.note("Exploration puis arrêt d'urgence depuis la page")
        page.get_by_role("button", name="Exploration").click()
        page.wait_for_timeout(1500)
        explore = b.tele()["mode"]
        n, debut = len(messages), time.monotonic()
        page.wait_for_timeout(2000)
        cadence = (len(messages) - n) / (time.monotonic() - debut)
        page.keyboard.press("Space")
        page.wait_for_timeout(500)
        b.verifier("IHM-002", "Mode choisi depuis la page", explore, "==", "explore")
        b.verifier("IHM-002", "Arrêt d'urgence depuis la page", b.tele()["estop"], "==", True)
        b.verifier("IHM-002", "Images de caméra affichées", page.locator("#cams img").count(), "==", 2)
        b.verifier("IHM-002", "Erreurs JavaScript", len(erreurs), "==", 0)
        b.verifier("IHM-003", "Cadence de la télémétrie", cadence, ">=", 10, "Hz")
        chrome.close()
