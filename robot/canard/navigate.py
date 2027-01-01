"""Navigation vers un point de la carte : planification puis suivi, tête en avant."""
from __future__ import annotations

import heapq
import math
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from .config import Config
from .drive import Twist, wrap
from .explore import BACKOFF_TIME, BLOCKED_EFFORT, BLOCKED_TIME
from .sensor_link import SensorSnapshot
from .settings import PURSUIT, QP, Settings
from .slam import CLIFF_RADIUS, HOLE, RES, SIZE, UNKNOWN, WALL, Pose, bounds, cell, center, dilate
from .trajectory import Trajectory

Point = tuple[float, float]

HOLE_CLEARANCE = CLIFF_RADIUS + 0.035  # m ; plus près, les capteurs de sol le verraient et feraient reculer
GOAL_SEARCH = 0.30  # m, un but trop près d'un obstacle est déplacé d'autant au plus
EDGE_COST = 2.5  # libre, mais au ras de l'inconnu : quelques cases isolées ne font pas un passage
GAP_COST, GAP_NEAR = 25.0, 1.0  # facteur, m : près d'un mur connu, l'inconnu est sans doute la suite du mur
HOLE_NEAR, HOLE_COST = 0.35, 3.0  # m, facteur : un trou n'est connu que là où un capteur l'a vu
ARRIVED = 0.04  # m
QP_LEAD = 0.08  # s, retard des moteurs compensé en lisant la trajectoire un peu plus loin
TOUCH_UP, TOUCH_UP_TIME = 0.10, 4.0  # m, s au plus : si près du but, se décaler sans se retourner
HOLE_BACKOFF = 0.5  # s de recul après avoir cessé de voir un trou ; plus loin, on toucherait l'autre bord d'un passage étroit
STALL_TIME = 1.5  # s sans avancer avant de chercher un autre trajet
BUDGET = 3.0, 6.0  # abandon après 3 fois la longueur du premier trajet, plus 6 m
MAX_RETRIES = 12  # échecs successifs sans se rapprocher du but


class Unreachable(Exception):
    """Aucun trajet possible sur la carte actuelle."""


# --- Planification ---

class CostMap:
    """Coût de passage par case, autour de la zone connue ; infini = interdit."""

    def __init__(self, grid: np.ndarray, start: Point, goal: Point, settings: Settings = Settings()):
        i0, i1, j0, j1 = bounds(grid, start, goal, margin=20)
        g = grid[i0:i1, j0:j1]
        solid = (g == WALL) | (g == HOLE)
        cost = np.where(g == UNKNOWN, settings.unknown_cost, 1.0)
        doubtful = dilate(g == WALL, GAP_NEAR / RES)
        cost[doubtful & dilate(g == UNKNOWN, 1.0)] = EDGE_COST
        cost[doubtful & (g == UNKNOWN)] = GAP_COST
        for radius, factor in ((7.0, 1.3), (5.0, 1.6)):  # préférer le large, sans l'imposer
            cost[dilate(solid, radius)] *= factor
        cost[dilate(g == HOLE, HOLE_NEAR / RES)] *= HOLE_COST
        cost[dilate(solid, settings.clearance / RES) | dilate(g == HOLE, HOLE_CLEARANCE / RES)] = np.inf
        # Bord de la grille : on ne sort pas de la carte.
        cost[0], cost[-1], cost[:, 0], cost[:, -1] = np.inf, np.inf, np.inf, np.inf
        # Le robot peut être plus près d'un obstacle que permis : il doit pouvoir en sortir.
        ii, jj = np.ogrid[i0:i1, j0:j1]
        near = np.hypot(ii - cell(start[1]), jj - cell(start[0])) * RES < 0.20
        cost[near & ~solid & np.isinf(cost)] = 6.0
        self.cost, self.i0, self.j0 = cost, i0, j0

    def index(self, p: Point) -> tuple[int, int]:
        return cell(p[1]) - self.i0, cell(p[0]) - self.j0

    def point(self, i: int, j: int) -> Point:
        return center(j + self.j0), center(i + self.i0)

    def line(self, a: Point, b: Point) -> float:
        """Coût du segment ab, en mètres équivalents."""
        length = math.dist(a, b)
        n = max(2, math.ceil(length / (RES / 2)))
        t = (np.arange(n) + 0.5) / n
        i = np.floor((a[1] + t * (b[1] - a[1])) / RES).astype(int) + SIZE // 2 - self.i0
        j = np.floor((a[0] + t * (b[0] - a[0])) / RES).astype(int) + SIZE // 2 - self.j0
        h, w = self.cost.shape
        if i.min() < 0 or j.min() < 0 or i.max() >= h or j.max() >= w:
            return math.inf
        return float(self.cost[i, j].mean() * length)

    def path_cost(self, points: list[Point]) -> float:
        return sum(self.line(a, b) for a, b in zip(points, points[1:]))


def reachable_goal(costs: CostMap, goal: Point) -> Point:
    """Le but, ou la case permise la plus proche."""
    i, j = costs.index(goal)
    if np.isfinite(costs.cost[i, j]):
        return goal
    ii, jj = np.nonzero(np.isfinite(costs.cost))
    d = np.hypot(ii - i, jj - j) * RES
    if not len(d) or d.min() > GOAL_SEARCH:
        raise Unreachable("point trop proche d'un obstacle ou d'un trou")
    k = int(d.argmin())
    return costs.point(int(ii[k]), int(jj[k]))


def plan(costs: CostMap, start: Point, goal: Point) -> list[Point]:
    """A* sur 8 voisins, puis lignes droites partout où elles ne coûtent pas plus."""
    h, w = costs.cost.shape
    cost = costs.cost.ravel().tolist()
    (si, sj), (gi, gj) = costs.index(start), costs.index(goal)
    source, target = si * w + sj, gi * w + gj
    moves = [(di * w + dj, math.hypot(di, dj) / 2) for di in (-1, 0, 1) for dj in (-1, 0, 1) if di or dj]
    best, parent, closed = {source: 0.0}, {}, set()
    heap = [(0.0, source)]
    while heap:
        _, n = heapq.heappop(heap)
        if n == target:
            break
        if n in closed:
            continue
        closed.add(n)
        for step, half in moves:
            m = n + step
            if m in closed or cost[m] == math.inf:
                continue
            value = best[n] + half * (cost[n] + cost[m])
            if value < best.get(m, math.inf):
                best[m], parent[m] = value, n
                heapq.heappush(heap, (value + math.hypot(m // w - gi, m % w - gj), m))
    else:
        raise Unreachable("aucun passage connu vers ce point")

    cells = [target]
    while cells[-1] != source:
        cells.append(parent[cells[-1]])
    points = [costs.point(n // w, n % w) for n in reversed(cells)]
    points[0], points[-1] = start, goal

    total = [best[n] * RES for n in reversed(cells)]
    out, k = [points[0]], 0
    while k < len(points) - 1:
        # Dichotomie grossière puis pas à pas : le point le plus lointain en ligne droite.
        far = k + 1
        for m in range(len(points) - 1, k + 1, -max(1, (len(points) - k) // 60)):
            if costs.line(points[k], points[m]) <= 1.01 * (total[m] - total[k]) + 1e-6:
                far = m
                break
        out.append(points[far])
        k = far
    return out


# --- Suivi ---

@dataclass(frozen=True)
class Route:
    goal_id: int
    points: tuple[Point, ...] = ()
    error: str | None = None
    holes: np.ndarray | None = field(default=None, compare=False, repr=False)  # centres des cases « trou », (n, 2)
    trajectory: Trajectory | None = field(default=None, compare=False, repr=False)  # avec l'algorithme QP


def length(points) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def follow(points, position: Point, ahead: float) -> tuple[Point, float, list[Point]]:
    """Point visé, distance restante et reste du trajet."""
    best = (math.inf, 0, points[0])
    for k, (a, b) in enumerate(zip(points, points[1:])):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((position[0] - a[0]) * dx + (position[1] - a[1]) * dy) / n)) if n else 0.0
        p = a[0] + t * dx, a[1] + t * dy
        d = math.dist(position, p)
        if d <= best[0]:
            best = d, k, p
    rest = [best[2], *points[best[1] + 1:]]
    target = rest[-1]
    for a, b in zip(rest, rest[1:]):
        d = math.dist(a, b)
        if d >= ahead and d > 0:
            target = a[0] + (b[0] - a[0]) * ahead / d, a[1] + (b[1] - a[1]) * ahead / d
            break
        ahead -= d
    return target, length(rest), rest


class Navigator:
    """Suit la route fournie par la cartographie ; appelé par la boucle de commande."""

    def __init__(self, cfg: Config):
        self._cfg = cfg
        self.settings = Settings(cfg.limits)
        self.goal_id = 0
        self.trips: deque[dict] = deque(maxlen=8)  # derniers trajets, du plus ancien au plus récent
        self.reset()

    def reset(self) -> None:
        self.state = "idle"
        self.goal: Point | None = None
        self.message: str | None = None
        self.path: list[Point] = []
        self.remaining = 0.0
        self.replan = False  # demande d'un nouveau trajet
        self._route: Route | None = None
        self._until = 0.0
        self._away = 0.0
        self._blocked_since: float | None = None
        self._still_since: float | None = None
        self._retries, self._closest = 0, math.inf
        self._budget = math.inf  # m
        self._last: Point | None = None
        self._started: float | None = None
        self._now = self._travelled = 0.0
        self._algorithms: set[str] = set()

    def start(self, goal: Point) -> None:
        self.reset()
        self.goal_id += 1
        self.goal, self.state = goal, "planning"

    @property
    def active(self) -> bool:
        return self.state in ("planning", "turn", "drive", "touch-up", "backoff")

    def _retry(self) -> None:
        """Le trajet n'est pas praticable : en demander un autre, sans insister sans fin."""
        self._still_since = self._blocked_since = None
        if self.remaining < self._closest - 0.3:
            self._closest, self._retries = self.remaining, 0
        self._retries += 1
        self.replan = True
        if self._retries > MAX_RETRIES:
            self._stop("failed", "passage impossible, trajet abandonné")

    @property
    def algorithm(self) -> str | None:
        """Algorithme réellement suivi : la poursuite remplace le QP quand son calcul échoue."""
        if self._route is None or not self._route.points:
            return None
        return QP if self._route.trajectory else PURSUIT

    def _stop(self, state: str, message: str | None = None) -> None:
        if self._started is not None:
            self.trips.append({"algorithms": sorted(self._algorithms), "state": state, "distance": self._travelled,
                               "duration": self._now - self._started})
            self._started = None
        self.state, self.message, self.path, self.remaining = state, message, [], 0.0

    def _back_off(self, danger: float, now: float, duration: float = BACKOFF_TIME) -> None:
        self._away, self._until = wrap(danger + math.pi), now + duration
        self.state = "backoff"

    def update(self, route: Route | None, pose: Pose, s: SensorSnapshot, applied: Twist, effort: float,
               now: float, bump=lambda direction: None) -> Twist:
        """`applied` : consigne autorisée au cycle précédent ; `bump` signale un choc."""
        if not self.active:
            return Twist()
        heading, cfg, self._now = pose[2], self.settings, now
        if s.cliffs:
            hits = [a for i, a in enumerate(self._cfg.geometry.cliff_angles) if s.cliffs >> i & 1]
            cx, cy = sum(map(math.cos, hits)), sum(map(math.sin, hits))
            if math.hypot(cx, cy) < 0.1:
                self._stop("failed", "trous de part et d'autre")
                return Twist()
            self._back_off(heading + math.atan2(cy, cx), now, HOLE_BACKOFF)
        elif self.state in ("drive", "turn") and effort > BLOCKED_EFFORT and applied.linear > 0.02:
            self._blocked_since = self._blocked_since or now
            if now - self._blocked_since > BLOCKED_TIME:
                bump(0.0)
                self._back_off(heading, now)
        else:
            self._blocked_since = None

        if self.state == "backoff":  # seul mouvement sans la tête en avant
            if now < self._until:
                away = wrap(self._away - heading)
                return Twist(cfg.backoff_speed * math.cos(away), cfg.backoff_speed * math.sin(away))
            if route and route.goal_id == self.goal_id and route.error:  # conclu pendant le recul : rien d'autre à attendre
                self._stop("failed", route.error)
                return Twist()
            self.state = "planning"
            self._route = route  # la route actuelle mène au danger : attendre la suivante
            self._retry()
            return Twist()

        if route is None or route.goal_id != self.goal_id:
            return Twist()
        if route is self._route and self.state == "planning":
            return Twist()
        if route.error:
            self._stop("failed", route.error)
            return Twist()
        if self.state == "planning":
            self.state = "turn"
        self._route = route
        if self._budget == math.inf:
            self._budget = BUDGET[0] * length(route.points) + BUDGET[1]
        if self._started is None:
            self._started = now
        self._algorithms.add(self.algorithm)
        moved = math.dist(pose[:2], self._last or pose[:2])
        self._budget, self._travelled = self._budget - moved, self._travelled + moved
        self._last = pose[:2]
        if self._budget < 0:  # à travers l'inconnu, on peut chercher longtemps un passage qui n'existe pas
            self._stop("failed", "aucun passage trouvé, trajet abandonné")
            return Twist()

        target, self.remaining, self.path = follow(route.points, pose[:2], cfg.lookahead)
        to_goal = math.dist(pose[:2], route.points[-1])
        if self.state == "touch-up" and to_goal >= TOUCH_UP:
            self.state = "turn"
        if to_goal < ARRIVED or (self.state == "touch-up" and now > self._until):
            self._stop("arrived")
            return Twist()
        error = wrap(math.atan2(target[1] - pose[1], target[0] - pose[0]) - heading)
        curvature, planned = 0.0, None
        # Les derniers centimètres visent le but lui-même, quel que soit l'algorithme.
        if route.trajectory and to_goal >= TOUCH_UP and self.remaining > 0.01:
            s, side = route.trajectory.project(*pose[:2])
            course, curvature, planned = route.trajectory.at(s + QP_LEAD * applied.linear)
            error = wrap(course - math.atan(cfg.qp_pull * side) - heading)
        turn_first = math.radians(cfg.turn_first)
        if to_goal < TOUCH_UP and (abs(error) > turn_first or self.state == "touch-up"):
            if self.state != "touch-up" and applied.linear > 0.01:
                return Twist()  # finir de freiner avant de changer de direction
            if self.state != "touch-up":
                self.state, self._until = "touch-up", now + TOUCH_UP_TIME
            return Twist(cfg.touch_up_speed * math.cos(error), cfg.touch_up_speed * math.sin(error))
        if abs(error) > turn_first:
            self.state = "turn"
        if self.state == "turn":
            if abs(error) > math.radians(cfg.turn_done):
                self._still_since = None
                # Aussi vite que le freinage le permet avant le cap voulu.
                rate = min(cfg.turn_speed, max(0.35, min(4.0 * abs(error), math.sqrt(1.3 * cfg.accel_angular * abs(error)))))
                return Twist(wz=math.copysign(rate, error))
            self.state = "drive"

        if applied.linear < 0.03:
            self._still_since = self._still_since or now
            if now - self._still_since > STALL_TIME:
                self.state, self._route = "planning", route
                self._retry()
                return Twist()
        else:
            self._still_since = None
        # Au plus vite : freiner seulement pour l'arrivée et les virages serrés.
        if planned is None:
            brake = min(cfg.brake_goal, cfg.accel_linear)
            speed = min(cfg.drive_speed, math.sqrt(2 * brake * max(0.0, self.remaining - ARRIVED + 0.01)) + 0.04,
                        cfg.drive_speed * max(0.25, 1 - abs(error) / turn_first))
            gain = cfg.pursuit_gain * min(1.0, to_goal / 0.15)  # tout près du but, sa direction change trop vite pour la suivre
        else:
            speed = min(cfg.drive_speed, planned) * max(0.25, math.cos(error))
            gain = cfg.qp_gain
        if route.holes is not None and len(route.holes) and np.hypot(*(route.holes - pose[:2]).T).min() < HOLE_NEAR:
            speed = min(speed, cfg.hole_speed)
        return Twist(speed, 0.0, max(-cfg.drive_turn, min(cfg.drive_turn, curvature * speed + gain * error)))
