"""Trajectoire par programmation quadratique : arrondir le chemin de A*, puis calculer la vitesse en chaque point.

Deux problèmes quadratiques se suivent :
1. la forme : des points aussi peu courbés que possible, chacun dans une zone rectangulaire sans obstacle ;
2. la vitesse : la plus grande possible, dans les limites des moteurs, des virages et du freinage.
La vitesse est calculée en fonction de la distance parcourue, et non du temps : si le filtre de sécurité
ralentit le robot, la trajectoire reste valable.
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass

import numpy as np

from . import qp
from .config import Config
from .drive import Twist, wheel_speeds
from .settings import Settings
from .slam import RES, SIZE

STEP = 0.05  # m entre deux points
MAX_STEPS = 100  # au-delà, les points s'espacent : le temps de calcul reste borné
MIN_LENGTH = 0.10  # m ; plus court, il n'y a rien à arrondir
MIN_SPEED = 0.05  # m/s ; plus lent, le robot se croirait bloqué
LARGE_COST = 2.1  # coût des cases libres les plus proches d'un obstacle : la courbe peut y passer
AROUND = 0.25  # m ; si près du robot, une case encore inconnue ne justifie pas un crochet
END = 0.03  # m, distance au but où la vitesse prévue devient minimale


@dataclass(frozen=True, eq=False)
class Trajectory:
    points: np.ndarray  # (n, 2)
    s: np.ndarray  # m, distance parcourue à chaque point
    heading: np.ndarray  # rad, continu (sans saut de 2π)
    curvature: np.ndarray  # 1/m
    speed: np.ndarray  # m/s
    solve_ms: float

    def project(self, x: float, y: float) -> tuple[float, float]:
        """Distance parcourue au point le plus proche, et écart latéral (positif à gauche)."""
        a, d = self.points[:-1], np.diff(self.points, axis=0)
        n = (d * d).sum(1)
        r = np.array((x, y)) - a
        t = np.clip((r * d).sum(1) / n, 0.0, 1.0)
        gap = r - t[:, None] * d
        k = int((gap * gap).sum(1).argmin())
        length = math.sqrt(n[k])
        return float(self.s[k] + t[k] * length), float((d[k, 0] * r[k, 1] - d[k, 1] * r[k, 0]) / length)

    def at(self, s: float) -> tuple[float, float, float]:
        """Cap, courbure et vitesse à la distance s."""
        return tuple(float(np.interp(s, self.s, v)) for v in (self.heading, self.curvature, self.speed))


def _resample(path: list[tuple[float, float]]) -> np.ndarray:
    """Points régulièrement espacés ; les sommets du chemin sont gardés."""
    p = np.array(path, float)
    lengths = np.hypot(*np.diff(p, axis=0).T)
    step = max(STEP, lengths.sum() / MAX_STEPS)
    out = [p[:1]]
    for a, b, d in zip(p, p[1:], lengths):
        if d > 1e-6:
            out.append(a + np.linspace(0, 1, math.ceil(d / step) + 1)[1:, None] * (b - a))
    return np.concatenate(out)


def _corridor(costs, ref: np.ndarray, width: float) -> tuple[np.ndarray, np.ndarray]:
    """Bornes (x, y) de chaque point. Le rectangle k contient les points k et k+1 : comme il est convexe,
    le segment qui les relie y reste aussi."""
    grid, (h, w), reach = costs.cost, costs.cost.shape, math.ceil(width / RES)
    low, high = ref - width, ref + width
    # Case de chaque point, en (colonne, ligne) pour suivre (x, y).
    cells = np.floor(ref / RES).astype(int) + SIZE // 2 - np.array((costs.j0, costs.i0))
    for k, (a, b) in enumerate(zip(cells, cells[1:])):
        (j0, i0), (j1, i1) = np.minimum(a, b), np.maximum(a, b) + 1
        limit = max(LARGE_COST, grid[a[1], a[0]], grid[b[1], b[0]])
        if math.dist(ref[k], ref[0]) < AROUND:
            limit = sys.float_info.max  # tout sauf une case interdite
        if not (grid[i0:i1, j0:j1] <= limit).all():  # le chemin passe en biais contre un coin : ne pas bouger
            low[k:k + 2] = high[k:k + 2] = ref[k:k + 2]
            continue
        sides = {0, 1, 2, 3}
        for _ in range(reach):
            for side in tuple(sides):
                strip = (grid[i0:i1, j0 - 1:j0], grid[i0:i1, j1:j1 + 1], grid[i0 - 1:i0, j0:j1], grid[i1:i1 + 1, j0:j1])[side]
                if strip.size and (strip <= limit).all():
                    j0, j1, i0, i1 = j0 - (side == 0), j1 + (side == 1), i0 - (side == 2), i1 + (side == 3)
                else:
                    sides.discard(side)
        origin = np.array((costs.j0, costs.i0)) - SIZE // 2
        box_low, box_high = (np.array((j0, i0)) + origin) * RES + 1e-3, (np.array((j1, i1)) + origin) * RES - 1e-3
        low[k:k + 2] = np.maximum(low[k:k + 2], box_low)
        high[k:k + 2] = np.minimum(high[k:k + 2], box_high)
    low[[0, -1]] = high[[0, -1]] = ref[[0, -1]]
    # Un point posé juste au bord d'une case doit rester admissible.
    return np.minimum(low, ref), np.maximum(high, ref)


def _shape(ref: np.ndarray, low: np.ndarray, high: np.ndarray, start: np.ndarray, smooth: float) -> np.ndarray:
    """Premier QP : min smooth⁴ ∫ courbure² + ∫ écart². x et y sont indépendants.
    `start` : direction de départ, respectée comme si le robot venait de là."""
    n = len(ref)
    h = np.hypot(*np.diff(ref, axis=0).T)
    bend, pull = np.zeros((n - 1, n)), np.zeros(n)
    for k in range(1, n - 1):
        mid = (h[k - 1] + h[k]) / 2
        bend[k, k - 1:k + 2] = np.array((1 / h[k - 1], -1 / h[k - 1] - 1 / h[k], 1 / h[k])) / math.sqrt(mid)
        pull[k] = mid
    wanted = np.zeros((n - 1, 2))
    bend[0, :2] = np.array((-1 / h[0], 1 / h[0])) / math.sqrt(h[0])
    wanted[0] = start / math.sqrt(h[0])
    w = smooth**4
    P = 2 * (w * bend.T @ bend + np.diag(pull))
    q = 2 * w * bend.T @ (bend @ ref - wanted)
    # Inconnue : l'écart au chemin, plus petit donc mieux conditionné que la position.
    return ref + np.stack([qp.solve(P, q[:, i], np.eye(n), low[:, i] - ref[:, i], high[:, i] - ref[:, i]) for i in (0, 1)], axis=1)


def _speeds(s: np.ndarray, top: np.ndarray, accel: float, brake: float, smooth: float) -> np.ndarray:
    """Second QP, sur b = v² : l'accélération vaut (db/ds)/2, donc toutes les limites sont linéaires.
    min ∫ (top² - b)² + smooth⁴ ∫ (d²b/ds²)²"""
    n, h = len(s), np.diff(s)
    unit = top.max() ** 2
    high = (top / top.max()) ** 2
    slope = np.zeros((n - 1, n))
    slope[range(n - 1), range(n - 1)], slope[range(n - 1), range(1, n)] = -1, 1
    bend = np.zeros((n - 2, n))
    for k in range(1, n - 1):
        mid = (h[k - 1] + h[k]) / 2
        bend[k - 1, k - 1:k + 2] = np.array((1 / h[k - 1], -1 / h[k - 1] - 1 / h[k], 1 / h[k])) / math.sqrt(mid)
    weight = np.zeros(n)
    weight[:-1], weight[1:] = h / 2, weight[1:] + h / 2
    P = 2 * (np.diag(weight) + smooth**4 * bend.T @ bend)
    b = qp.solve(P, -2 * weight * high, np.vstack([np.eye(n), slope]),
                 np.concatenate([np.full(n, MIN_SPEED**2 / unit), -2 * brake * h / unit]),
                 np.concatenate([high, 2 * accel * h / unit]))
    return np.sqrt(np.clip(b, 0.0, high) * unit)


def optimise(costs, path: list[tuple[float, float]], heading: float, holes: np.ndarray, hole_near: float,
             cfg: Config, settings: Settings) -> Trajectory | None:
    """Trajectoire autour du chemin de A*. `heading` : cap de départ.
    None si le chemin est trop court ; qp.NoSolution si le calcul échoue."""
    started = time.perf_counter()
    ref = _resample(path)
    if len(ref) < 3 or math.dist(path[0], path[-1]) < MIN_LENGTH:
        return None
    low, high = _corridor(costs, ref, settings.qp_corridor)
    points = _shape(ref, low, high, np.array((math.cos(heading), math.sin(heading))), settings.qp_smooth)
    d = np.diff(points, axis=0)
    h = np.hypot(*d.T)
    if h.min() < 1e-4:
        raise qp.NoSolution("points confondus")
    if not math.isfinite(costs.path_cost([tuple(p) for p in points.tolist()])):
        raise qp.NoSolution("trajectoire hors de la zone libre")

    s = np.concatenate([[0.0], np.cumsum(h)])
    course = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    mid = (h[:-1] + h[1:]) / 2
    bends = np.diff(course) / mid
    curvature = np.concatenate([bends[:1], bends, [0.0]])
    along = np.concatenate([course[:1], (course[:-1] * h[1:] + course[1:] * h[:-1]) / (h[:-1] + h[1:]), course[-1:]])

    bend = np.abs(curvature) + 1e-9
    change = np.abs(np.gradient(curvature, s)) + 1e-9
    wheels = np.array([max(map(abs, wheel_speeds(Twist(1.0, 0.0, k), cfg.geometry))) for k in curvature])
    brake = min(settings.brake_goal, settings.accel_linear)
    top = np.minimum.reduce([
        np.full(len(s), settings.drive_speed),
        cfg.limits.max_wheel / wheels,
        settings.drive_turn / bend,
        np.sqrt(settings.qp_lateral / bend),
        np.sqrt(settings.accel_angular / change),
        np.sqrt(2 * brake * np.maximum(0.0, s[-1] - s - END)) + 0.04])
    if len(holes):
        near = np.hypot(points[:, None, 0] - holes[:, 0], points[:, None, 1] - holes[:, 1]).min(1) < hole_near
        top[near] = np.minimum(top[near], settings.hole_speed)
    speed = _speeds(s, np.maximum(top, MIN_SPEED + 1e-3), settings.accel_linear, brake, settings.qp_speed_smooth)
    return Trajectory(points, s, along, curvature, speed, 1000 * (time.perf_counter() - started))
