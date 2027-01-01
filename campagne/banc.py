"""Pilotage d'un essai : simulateur dédié, commandes, mesures, verdicts."""
from __future__ import annotations

import http.client
import json
import math
import operator
import pathlib
import subprocess
import sys
import time
from dataclasses import asdict, dataclass

ROOT = pathlib.Path(__file__).resolve().parent.parent
MIN_REALTIME = 0.95  # en moyenne
MIN_REALTIME_SECOND = 0.80  # sur la pire seconde
OPERATORS = {"<=": operator.le, ">=": operator.ge, "==": operator.eq}


@dataclass
class Critere:
    exigence: str
    description: str
    valeur: float | int | str | bool
    operateur: str
    limite: float | int | str | bool
    unite: str
    ok: bool


class Client:
    """Client HTTP minimal à connexion persistante."""

    def __init__(self, port: int):
        self._port = port
        self._conn: http.client.HTTPConnection | None = None

    def request(self, method: str, path: str, body=None, headers=None) -> tuple[int, object]:
        data = None if body is None else json.dumps(body)
        headers = {"Content-Type": "application/json", **(headers or {})}
        for attempt in (0, 1):
            try:
                if self._conn is None:
                    self._conn = http.client.HTTPConnection("127.0.0.1", self._port, timeout=3)
                self._conn.request(method, path, data, headers)
                r = self._conn.getresponse()
                raw = r.read()
                try:
                    return r.status, json.loads(raw)
                except ValueError:
                    return r.status, raw
            except (OSError, http.client.HTTPException):
                self._conn = None
                if attempt:
                    raise

    def get(self, path: str):
        return self.request("GET", path)[1]


def ecart_angle(a: float, b: float) -> float:
    return (a - b + math.pi) % (2 * math.pi) - math.pi


class Banc:
    def __init__(self, monde: str, dossier: pathlib.Path, offset: int):
        self.dossier = dossier
        self.offset = offset
        self.port_robot, self.port_sim = 8080 + offset, 8090 + offset
        self.url = f"http://127.0.0.1:{self.port_robot}"
        self.robot, self.sim = Client(self.port_robot), Client(self.port_sim)
        self.criteres: list[Critere] = []
        self.notes: list[tuple[float, str]] = []  # (temps simulé, étape), incrustées dans la vidéo
        self.mesures: dict = {}
        self._realtime: dict[int, float] = {}  # facteur temps réel, par seconde simulée
        self._journal = open(dossier / "journal.log", "w", encoding="utf-8")
        self._proc = subprocess.Popen(
            [sys.executable, "-m", "sim", "--world", monde, "--port-offset", str(offset)],
            cwd=ROOT, stdout=self._journal, stderr=subprocess.STDOUT)

    # --- Cycle de vie ---

    def attendre_demarrage(self) -> None:
        def pret():
            s = self.tele()["sensors"]
            return s and s["firmware"] and self.etat()["ring"]
        self.attendre(pret, 30, "démarrage du simulateur")

    def enregistrer(self) -> None:
        self.sim.request("POST", "/api/record", {"start": True})

    def terminer(self, trace: pathlib.Path) -> int:
        return self.sim.request("POST", "/api/record", {"stop": str(trace)})[1]["images"]

    def fermer(self) -> None:
        import psutil
        try:
            parent = psutil.Process(self._proc.pid)
            family = parent.children(recursive=True) + [parent]
        except psutil.NoSuchProcess:
            family = []
        for p in family:
            try:
                p.kill()
            except psutil.NoSuchProcess:
                pass
        self._journal.close()

    # --- Lecture ---

    def etat(self) -> dict:
        """État vrai du simulateur."""
        s = self.sim.get("/api/state")
        self._realtime[int(s["t"])] = s["realtime"]
        return s

    def tele(self) -> dict:
        """Ce que le robot publie."""
        return self.robot.get("/api/status")

    def evenements(self, nom: str, depuis: float = 0) -> list:
        return [e for e in self.sim.get(f"/api/events?since={depuis}") if e[1] == nom]

    @property
    def temps_reel(self) -> tuple[float, float]:
        """Moyenne et pire seconde ; le démarrage (3 s) est exclu."""
        v = [f for t, f in self._realtime.items() if t > 3] or [0.0]
        return sum(v) / len(v), min(v)

    # --- Commandes ---

    def attendre(self, condition, delai: float, quoi: str) -> float:
        debut = time.monotonic()
        while time.monotonic() - debut < delai:
            try:
                if condition():
                    return time.monotonic() - debut
            except (OSError, http.client.HTTPException, KeyError, TypeError):
                pass
            time.sleep(0.02)
        raise TimeoutError(f"{quoi} : rien après {delai} s")

    def pause(self, duree: float) -> None:
        time.sleep(duree)

    def note(self, texte: str) -> None:
        self.notes.append((self.etat()["t"], texte))

    def commande(self, nom: str, **corps) -> int:
        return self.robot.request("POST", f"/api/{nom}", corps)[0]

    def mode(self, mode: str) -> None:
        assert self.commande("mode", mode=mode) == 200, f"mode {mode} refusé : {self.tele()['fault']}"
        if mode != "idle":
            self.attendre(lambda: self.tele()["motors_ready"], 5, "moteurs prêts")

    def defaut(self, **corps) -> None:
        code, reponse = self.sim.request("POST", "/api/faults", corps)
        assert code == 200, reponse

    def batterie(self, **charges) -> None:
        assert self.sim.request("POST", "/api/battery", charges)[0] == 200

    def programme(self, action: str) -> float:
        """Agit sur le programme du Pi ; renvoie le temps simulé de l'action."""
        return self.sim.request("POST", "/api/robot", {"action": action})[1]["t"]

    def placer(self, x: float, y: float, cap: float = 0.0) -> None:
        """Pose le robot ; cap en degrés."""
        code, _ = self.sim.request("POST", "/api/pose", {"x": x, "y": y, "heading": math.radians(cap)})
        assert code == 200, "position refusée"
        time.sleep(0.35)  # stabilisation et nouvelles mesures

    def rouler(self, vx=0.0, vy=0.0, wz=0.0, duree=1.0, jusqua=None) -> list[dict]:
        """Consigne en repère robot répétée à 20 Hz ; renvoie les états successifs."""
        etats, debut = [], time.monotonic()
        while time.monotonic() - debut < duree:
            self.commande("cmd_vel", vx=vx, vy=vy, wz=wz)
            etats.append(self.etat())
            if jusqua and jusqua(etats[-1]):
                break
            time.sleep(0.045)
        return etats

    def rouler_monde(self, direction: float, vitesse: float, cap: float, **kw) -> list[dict]:
        """Translation selon une direction du monde, le robot ayant le cap donné (degrés)."""
        a = math.radians(direction - cap)
        return self.rouler(vitesse * math.cos(a), vitesse * math.sin(a), **kw)

    def arreter(self, duree: float = 0.6) -> dict:
        self.commande("cmd_vel", vx=0, vy=0, wz=0)
        time.sleep(duree)
        return self.etat()

    # --- Verdicts ---

    def verifier(self, exigence: str, description: str, valeur, operateur: str, limite, unite: str = "") -> bool:
        if isinstance(valeur, float):
            valeur = round(valeur, 4)
        ok = bool(OPERATORS[operateur](valeur, limite))
        self.criteres.append(Critere(exigence, description, valeur, operateur, limite, unite, ok))
        return ok

    def resultat(self) -> dict:
        return {"criteres": [asdict(c) for c in self.criteres], "mesures": self.mesures, "notes": self.notes,
                "temps_reel": [round(v, 3) for v in self.temps_reel]}


def vitesse(e: dict) -> float:
    return math.hypot(e["velocity"]["x"], e["velocity"]["y"])


def deplacement(a: dict, b: dict) -> tuple[float, float]:
    return b["pose"]["x"] - a["pose"]["x"], b["pose"]["y"] - a["pose"]["y"]


def marge_roue(e: dict, bord: float) -> float:
    """Distance entre la roue la plus avancée vers l'est et un bord en x = `bord`."""
    cap = e["pose"]["heading"]
    return bord - e["pose"]["x"] - max(0.09 * math.cos(cap + math.radians(a)) for a in (60, 180, 300))


def navigateur(p):
    """Chrome ou Edge, sans fenêtre, piloté par Playwright."""
    from playwright.sync_api import Error
    for canal in ("chrome", "msedge"):
        try:
            return p.chromium.launch(channel=canal)
        except Error:
            continue
    raise RuntimeError("Chrome ou Edge est nécessaire")


class Repere:
    """Passage entre le repère du simulateur et celui de la carte, dont l'origine est la pose de départ."""

    def __init__(self, depart: dict):
        self._x, self._y, self._cap = (depart["pose"][k] for k in ("x", "y", "heading"))

    def carte(self, x: float, y: float) -> tuple[float, float]:
        c, s, dx, dy = math.cos(self._cap), math.sin(self._cap), x - self._x, y - self._y
        return c * dx + s * dy, -s * dx + c * dy

    def monde(self, x: float, y: float) -> tuple[float, float]:
        c, s = math.cos(self._cap), math.sin(self._cap)
        return self._x + c * x - s * y, self._y + s * x + c * y

    def erreur(self, estimee: dict, vraie: dict) -> tuple[float, float]:
        """Écart de position (m) et de cap (°) d'une pose estimée par le robot."""
        x, y = self.monde(estimee["x"], estimee["y"])
        p = vraie["pose"]
        return (math.hypot(x - p["x"], y - p["y"]),
                abs(math.degrees(ecart_angle(estimee["heading"] + self._cap, p["heading"]))))


def obstacles_carte(b: Banc, monde: str, repere: Repere):
    """Distance (m) entre chaque case « obstacle » de la carte du robot et le décor réel le plus proche."""
    import base64

    import mujoco
    import numpy as np

    from sim.world import build_mjcf
    modele = mujoco.MjModel.from_xml_string(build_mjcf(monde))
    donnees = mujoco.MjData(modele)
    mujoco.mj_forward(modele, donnees)
    groupes, geom = np.array([1, 0, 0, 0, 0, 0], np.uint8), np.empty(1, np.int32)
    carte = b.robot.get("/api/map")
    cases = np.frombuffer(base64.b64decode(carte["cells"]), np.uint8).reshape(carte["height"], carte["width"])
    ecarts, r = [], carte["resolution"]
    for i, j in zip(*np.nonzero(cases == 2)):
        x, y = repere.monde(carte["x"] + (j + 0.5) * r, carte["y"] + (i + 0.5) * r)
        distances = [math.inf]
        for z in (0.105, 0.15, 0.4, 0.7):  # les faisceaux montent jusqu'à 0,9 m à 4 m
            for k in range(16):
                a = k * math.pi / 8
                d = mujoco.mj_ray(modele, donnees, np.array([x, y, z]), np.array([math.cos(a), math.sin(a), 0.0]), groupes, 1, -1, geom, None)
                if d >= 0:
                    distances.append(d)
        ecarts.append(min(distances))
    return np.array(ecarts)


def suivre_destination(b: Banc, delai: float) -> dict:
    """Attend la fin d'un trajet et relève ce que fait vraiment le robot."""
    debut = avant = b.etat()
    ecarts, vitesses, tours, chemin, reculs, etat = [], [], 0.0, 0.0, 0, None
    while avant["t"] - debut["t"] < delai:
        b.pause(0.04)
        nav, e = b.tele()["nav"], b.etat()
        v = vitesse(e)
        chemin += math.hypot(*deplacement(avant, e))
        tours += abs(ecart_angle(e["pose"]["heading"], avant["pose"]["heading"]))
        reculs += nav["state"] == "backoff" and etat != "backoff"
        etat, avant = nav["state"], e
        vitesses.append(v)
        if v > 0.05 and etat in ("drive", "touch-up"):
            direction = math.atan2(e["velocity"]["y"], e["velocity"]["x"])
            ecarts.append(abs(math.degrees(ecart_angle(direction, e["pose"]["heading"]))))
        if etat in ("arrived", "failed", "idle") or e["fallen"]:
            break
    b.pause(0.3)
    return {"etat": etat, "message": nav["message"], "duree": avant["t"] - debut["t"], "chemin": chemin, "rotation": tours,
            "ecart_cap_max": max(ecarts, default=0.0), "vitesse_max": max(vitesses), "reculs": reculs, "fin": b.etat(),
            "contacts": len(b.evenements("contact", debut["t"]))}
