"""Fil d'exécution de la cartographie : SLAM, planification et carte pour la page web."""
from __future__ import annotations

import base64
import logging
import math
import threading
import time
from collections import deque

import numpy as np

from .config import Config
from .drive import wrap
from .navigate import HOLE_NEAR, CostMap, Point, Route, Unreachable, follow, plan, reachable_goal
from .qp import NoSolution
from .sensor_link import N_CLIFF, STATUS_FAULT, STATUS_VALID, SensorSnapshot
from .settings import QP, Settings
from .slam import FAULT, HOLE, NO_ECHO, RES, Pose, Sample, Slam, bounds, center
from .trajectory import Trajectory, optimise

log = logging.getLogger(__name__)

SENSOR_DELAY = 0.04  # s, âge moyen d'une mesure de la couronne à sa réception
GRID_PERIOD = 0.4  # s
REPLAN_PERIOD = 1.0  # s, recherche d'un trajet plus court
AHEAD = 0.20  # m, point du trajet qui donne sa direction de départ
TURN_COST = 0.25  # m par radian
ORIGIN: Pose = (0.0, 0.0, 0.0)


def turn_cost(points: list[Point], pose: Pose) -> float:
    """Rotation nécessaire pour prendre ce trajet, en mètres équivalents. Sans elle, le robot hésite
    entre deux trajets voisins et fait demi-tour à chaque fois."""
    x, y = follow(points, pose[:2], AHEAD)[0]
    if math.dist((x, y), pose[:2]) < 0.05:
        return 0.0
    return TURN_COST * abs(wrap(math.atan2(y - pose[1], x - pose[0]) - pose[2]))


class Mapper:
    """Seul ce fil touche au SLAM ; la boucle de commande lui dépose des messages."""

    def __init__(self, cfg: Config):
        self._cfg = cfg
        self.settings = Settings(cfg.limits)
        self._slam = Slam(cfg.geometry)
        self._inbox: deque = deque(maxlen=500)
        self._history: deque[tuple[float, Pose]] = deque(maxlen=20)
        self._last_received = 0.0
        self._board_ms = 0
        self._floor_seen = 0  # capteurs de sol ayant vu le sol depuis le démarrage de la carte capteurs
        self._wake = threading.Event()
        self._running = True
        self._goal: tuple[int, Point] | None = None
        self._planned = 0.0  # instant de la dernière recherche
        self._odometry: Pose = ORIGIN
        self.route: Route | None = None
        self.correction: Pose = ORIGIN
        self.map: dict | None = None  # dernière carte publiée
        self.version = 0
        self._published = -1  # version du SLAM déjà publiée
        self._grid = self._slam.grid()
        self._thread = threading.Thread(target=self._run, name="mapping", daemon=True)

    # --- Appelé par la boucle de commande ---

    def feed(self, odometry: Pose, turn_rate: float, sensors: SensorSnapshot, now: float) -> None:
        self._history.append((now, odometry))
        self._odometry = odometry
        if sensors.received == self._last_received:
            return
        self._last_received = sensors.received
        # La mesure date d'avant sa réception : reprendre la pose de cet instant.
        when = sensors.received - SENSOR_DELAY
        pose = min(self._history, key=lambda h: abs(h[0] - when))[1]
        ranges = tuple(mm / 1000 if st == STATUS_VALID else FAULT if st == STATUS_FAULT else NO_ECHO
                       for mm, st in sensors.ring)
        # Un capteur de sol en panne, ou qui n'a encore rien mesuré, vaut un trou pour l'arrêt, mais pas
        # pour la carte : au démarrage, des trous fantômes enfermeraient le robot.
        if sensors.board_ms < self._board_ms:
            self._floor_seen = 0
        self._board_ms = sensors.board_ms
        self._floor_seen |= ~sensors.cliffs
        holes = [i for i in range(N_CLIFF)
                 if sensors.cliffs & self._floor_seen & 1 << i and sensors.cliff[i][1] != STATUS_FAULT]
        self._inbox.append(("sample", Sample(pose, ranges, turn_rate, sensors.gyro_ok), odometry, holes))

    def bump(self, odometry: Pose, direction: float) -> None:
        self._inbox.append(("bump", odometry, direction))
        self._wake.set()

    def set_goal(self, goal_id: int, goal: Point) -> None:
        self._inbox.append(("goal", goal_id, goal))
        self._wake.set()

    def replan(self) -> None:
        self._inbox.append(("replan",))
        self._wake.set()

    def clear_goal(self) -> None:
        self._inbox.append(("goal", 0, None))

    def reset(self) -> None:
        self._history.clear()
        self._inbox.clear()
        self._odometry = ORIGIN
        self.correction = ORIGIN
        self._inbox.append(("reset",))
        self._wake.set()

    # --- Fil de cartographie ---

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        self._wake.set()
        if self._thread.is_alive():
            self._thread.join(2)

    def _run(self) -> None:
        refreshed = 0.0
        while self._running:
            urgent = self._wake.wait(0.1)
            self._wake.clear()
            try:
                self.step(time.monotonic(), urgent or time.monotonic() - refreshed > GRID_PERIOD)
                if time.monotonic() - refreshed > GRID_PERIOD:
                    refreshed = time.monotonic()
            except Exception:
                # Sans carte, plus de navigation, mais le robot reste pilotable.
                log.exception("cartographie : erreur")
                if self._goal:
                    self.route = Route(self._goal[0], error="cartographie en défaut")
                    self._goal = None

    def step(self, now: float, refresh: bool = True) -> None:
        force = False
        while self._inbox:
            kind, *args = self._inbox.popleft()
            if kind == "sample":
                sample, odometry, holes = args
                self._slam.add(sample)
                for i in holes:
                    self._slam.mark_hole(odometry, i)
            elif kind == "bump":
                self._slam.mark_bump(*args)
            elif kind == "replan":
                force = True
            elif kind == "goal":
                self._goal = (args[0], args[1]) if args[1] else None
                self.route, force = None, True
            elif kind == "reset":
                self._slam.reset()
                self._goal = self.route = None
                self._published = -1
        if not self._inbox:  # sinon une remise à zéro vient peut-être d'arriver
            self.correction = self._slam.offset
        if refresh or force:
            self._refresh()
            if self._goal:
                self._plan(now, force)

    def _refresh(self) -> None:
        if self.map and self._published == self._slam.version:
            return
        self._published = self._slam.version
        self._grid = grid = self._slam.grid()
        i0, i1, j0, j1 = bounds(grid)
        cells = grid[i0:i1, j0:j1]
        self.version += 1
        self.map = {"version": self.version, "resolution": RES,
                    "x": center(j0) - RES / 2, "y": center(i0) - RES / 2, "width": j1 - j0, "height": i1 - i0,
                    "matches": self._slam.matches,
                    "cells": base64.b64encode(cells.tobytes()).decode()}

    def _plan(self, now: float, force: bool) -> None:
        """Garde le trajet tant qu'il reste praticable et qu'aucun autre n'est nettement meilleur."""
        goal_id, goal = self._goal
        cfg = self.settings  # une seule lecture : un réglage peut changer pendant le calcul
        pose = self._slam.pose(self._odometry)
        start = pose[:2]
        costs = CostMap(self._grid, start, goal, cfg)
        old = self.route
        current = math.inf
        if old and old.points and not force:
            rest = [start, *follow(old.points, start, AHEAD)[2][1:]]
            current = costs.path_cost(rest) + turn_cost(rest, pose)
            if math.isfinite(current) and now - self._planned < REPLAN_PERIOD:
                return
        self._planned = now
        try:
            points = plan(costs, start, reachable_goal(costs, goal))

            def worthwhile() -> bool:  # remplacer un trajet praticable seulement par un trajet nettement meilleur
                return (math.isinf(current)
                        or costs.path_cost(points) + turn_cost(points, pose) < (1 - cfg.replan_gain / 100) * current)

            if not worthwhile():
                return
            i, j = np.nonzero(self._grid == HOLE)
            holes, trajectory = np.stack([center(j), center(i)], axis=1), None
            if cfg.algorithm == QP:
                trajectory = self._optimise(costs, points, pose, holes, cfg)
            if trajectory:
                points = [tuple(p) for p in trajectory.points.tolist()]
                if not worthwhile():
                    return
            self.route = Route(goal_id, tuple(points), holes=holes, trajectory=trajectory)
        except Unreachable as e:
            self.route = Route(goal_id, error=str(e))
            self._goal = None

    def _optimise(self, costs: CostMap, points: list[Point], pose: Pose, holes: np.ndarray, cfg: Settings) -> Trajectory | None:
        """Trajectoire QP ; None si elle est impossible : la poursuite suivra alors le chemin de A*."""
        if len(points) < 2:  # le but est dans la case du robot
            return None
        # Direction générale du départ : les premiers centimètres de A* font parfois un crochet.
        x, y = follow(points, pose[:2], AHEAD)[0]
        course = math.atan2(y - pose[1], x - pose[0])
        aligned = abs(wrap(course - pose[2])) < math.radians(cfg.turn_first)  # sinon, le robot tournera d'abord sur place
        try:
            return optimise(costs, points, pose[2] if aligned else course, holes, HOLE_NEAR, self._cfg, cfg)
        except NoSolution as e:
            log.warning("QP sans solution (%s) : poursuite", e)
            return None
