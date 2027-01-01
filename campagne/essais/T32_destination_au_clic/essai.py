"""Un vrai navigateur clique cinq fois sur la carte de la page. Le robot doit rejoindre chaque point, d'une pièce
à l'autre, tête en avant et au plus vite. Temps idéal : plus court chemin à 0,46 m/s et rotation initiale à 4,4 rad/s."""
import math

from playwright.sync_api import sync_playwright

from campagne.banc import Banc, Repere, ecart_angle, navigateur, suivre_destination

TITRE = "Destination donnée par un clic sur la carte"
MONDE = "appartement"
EXCLUSIF = True  # navigateur et simulateur se disputent le processeur
# Destination, puis points de passage du plus court chemin
BUTS = (((4.3, 3.1), ()), ((6.0, 3.1), ()), ((6.0, 4.15), ()), ((7.5, 3.1), ((6.25, 3.6),)), ((4.0, 3.1), ()))


def run(b: Banc) -> None:
    repere, resultats = Repere(b.etat()), []
    with sync_playwright() as p:
        chrome = navigateur(p)
        page = chrome.new_page(viewport={"width": 1280, "height": 1000})
        page.goto(b.url, wait_until="domcontentloaded")
        page.wait_for_function("view !== null")
        for k, (but, passages) in enumerate(BUTS):
            page.wait_for_timeout(900)
            depart = b.etat()["pose"]
            etapes = [(depart["x"], depart["y"]), *passages, but]
            tour = abs(ecart_angle(math.atan2(etapes[1][1] - etapes[0][1], etapes[1][0] - etapes[0][0]), depart["heading"]))
            ideal = sum(map(math.dist, etapes, etapes[1:])) / 0.46 + tour / 4.4
            x, y = repere.carte(*but)
            px = page.evaluate("""([x, y]) => { const c = document.querySelector('#map'), r = c.getBoundingClientRect(), k = r.width / c.width;
                return [(x - view.x) * view.S * k, (view.y - y) * view.S * k]; }""", [x, y])
            b.note(f"Clic {k + 1} sur la carte")
            page.locator("#map").click(position={"x": px[0], "y": px[1]})
            b.attendre(lambda: b.tele()["mode"] == "goto" and b.tele()["nav"]["state"] in ("turn", "drive"), 6, "départ")
            if k == 3:
                page.wait_for_timeout(2500)
                page.screenshot(path=str(b.dossier / "page_carte.png"))
            r = suivre_destination(b, 60)
            fin = r.pop("fin")
            r |= {"but": but, "erreur_m": math.dist(but, (fin["pose"]["x"], fin["pose"]["y"])), "temps_ideal_s": ideal,
                  "duree_s": fin["t"] - b.notes[-1][0] - 0.3, "chute": fin["fallen"]}
            resultats.append(r)
        chrome.close()
    b.mesures = {"trajets": resultats}
    total, ideal = sum(r["duree_s"] for r in resultats), sum(r["temps_ideal_s"] for r in resultats)
    b.verifier("IHM-009", "Clics suivis d'une arrivée, sur 5", sum(r["etat"] == "arrived" for r in resultats), "==", 5)
    b.verifier("CTL-009", "Distance maximale entre le robot arrêté et le point cliqué", max(r["erreur_m"] for r in resultats), "<=", 0.10, "m")
    b.verifier("CTL-009", "Contacts et chutes", sum(r["contacts"] + r["chute"] for r in resultats), "==", 0)
    b.verifier("CTL-010", "Écart maximal entre le cap et la vitesse", max(r["ecart_cap_max"] for r in resultats), "<=", 10, "°")
    b.verifier("CTL-011", "Vitesse maximale la plus faible des 5 trajets", min(r["vitesse_max"] for r in resultats), ">=", 0.40, "m/s")
    b.verifier("CTL-011", "Durée totale rapportée au temps idéal", total / ideal, "<=", 1.25)
