"""Carte et localisation (SLAM) à partir de l'odométrie et des 24 faisceaux de télémétrie.

Les mesures s'accumulent sur une courte portion de trajet (une « fenêtre »).
La fenêtre est alors recalée sur la carte existante, ce qui corrige la dérive
de l'odométrie (cap de la centrale inertielle, distance des roues), puis elle y est ajoutée. Il n'y a pas d'optimisation globale
des anciennes poses : une erreur ajoutée à la carte n'est pas reprise ensuite.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from .config import BEAMS, Geometry
from .drive import wrap
from .sensor_link import STATUS_VALID

RES = 0.05  # m par case
SIZE = 480  # cases : 24 x 24 m, départ au centre
UNKNOWN, FREE, WALL, HOLE = 0, 1, 2, 3
CLIFF_RADIUS = 0.189  # m, point visé par les capteurs de sol
HOLE_EDGE = 0.05  # m
MAX_HIT, MAX_FREE = 3.5, 4.5  # m ; au-delà, le faisceau est trop large pour situer l'obstacle
NO_ECHO, FAULT = -1.0, -2.0  # distances particulières d'un Sample
EMPTY = 1.2  # m supposés libres sans écho ; au-delà, un mur vu en biais ou un objet sombre peut ne rien renvoyer
OCCUPIED = 0.8  # seuil sur le logarithme des chances
LOG_MAX = 6.0
# Recalage : écarts plausibles de l'odométrie sur une fenêtre, et poids de ce rappel.
SIGMA_XY = 0.045
SIGMA_TURN, SIGMA_TURN_WHEELS = math.radians(0.6), math.radians(2.45)  # avec et sans centrale inertielle
PRIOR = 0.01
# Échelle du gyromètre : fausse de 0,5 % au plus d'après sa fiche, mais 0,5 % font 2° par tour.
# Chaque recalage la mesure, d'autant mieux que le robot a tourné (filtre de Kalman à une variable).
SCALE_SPREAD = 0.005
SCALE_NOISE = math.radians(1.0)  # erreur d'un recalage
WINDOW = 1.0  # m de trajet par fenêtre
MATCH_RANGE = 2.0  # m, échos utilisés pour le recalage
MIN_GAIN = 0.002  # gain de ressemblance exigé pour corriger la pose
MAX_TURN_RATE = 1.0  # rad/s ; au-delà, le retard des mesures décalerait les murs : elles sont ignorées
STILL_SAMPLES = 6  # mesures gardées par position : de quoi être sûr de l'espace libre dès le départ
CHUNK = 8  # mesures traitées d'un coup : le calcul rend vite la main à la boucle de commande

Pose = tuple[float, float, float]


def compose(a: Pose, b: Pose) -> Pose:
    """Pose b, exprimée dans le repère a, ramenée dans le repère de a."""
    c, s = math.cos(a[2]), math.sin(a[2])
    return a[0] + c * b[0] - s * b[1], a[1] + s * b[0] + c * b[1], wrap(a[2] + b[2])


def inverse(p: Pose) -> Pose:
    c, s = math.cos(p[2]), math.sin(p[2])
    return -c * p[0] - s * p[1], s * p[0] - c * p[1], -p[2]


def cell(v: float) -> int:
    return math.floor(v / RES) + SIZE // 2


def center(i: float) -> float:
    return (i - SIZE // 2 + 0.5) * RES


@dataclass(frozen=True)
class Sample:
    pose: Pose  # odométrie brute au moment de la mesure
    ranges: tuple[float, ...]  # m depuis la coque, NO_ECHO ou FAULT
    turn_rate: float = 0.0  # rad/s
    gyro: bool = True  # cap donné par la centrale inertielle


def _disc(radius: float) -> list[tuple[int, int]]:
    """Cases à moins de `radius` cases du centre."""
    n = math.floor(radius)
    return [(i, j) for i in range(-n, n + 1) for j in range(-n, n + 1) if i * i + j * j <= radius * radius]


def dilate(mask: np.ndarray, radius: float) -> np.ndarray:
    out = mask.copy()
    h, w = mask.shape
    for i, j in _disc(radius):
        out[max(0, i):h + min(0, i), max(0, j):w + min(0, j)] |= \
            mask[max(0, -i):h - max(0, i), max(0, -j):w - max(0, j)]
    return out


class Slam:
    def __init__(self, geometry: Geometry):
        self._angles = np.array(geometry.ring_angles)
        mounts = np.repeat(geometry.ring_mounts, BEAMS)
        self._mount = geometry.ring_radius * np.stack((np.cos(mounts), np.sin(mounts)))  # [2, 24]
        self._cliff_angles = geometry.cliff_angles
        # Propriété du capteur : conservée quand la carte est effacée.
        self.scale = 0.0  # part des rotations annoncée en trop
        self._scale_var = SCALE_SPREAD**2
        spread = np.radians([-4.0, 0.0, 4.0])
        self._ray_angles = (self._angles[:, None] + spread).ravel()
        self._ray_mount = np.repeat(self._mount, 3, axis=1)  # [2, 72]
        self._steps = np.arange(0.02, MAX_FREE, 0.04)
        self.reset()

    def reset(self) -> None:
        """Efface la carte."""
        self.log = np.zeros((SIZE, SIZE), np.float32)  # murs et espace libre, [y, x]
        self.marks = np.zeros((SIZE, SIZE), bool)  # trous
        self.bumps = np.zeros((SIZE, SIZE), bool)  # chocs contre un objet non vu
        self.correction: Pose = (0.0, 0.0, 0.0)  # repère odométrie -> repère carte
        self.window: list[Sample] = []
        self.matches = 0  # recalages acceptés
        self.version = 0
        self._travel = 0.0
        self._raw: Pose | None = None  # dernière odométrie reçue...
        self._fixed: Pose = (0.0, 0.0, 0.0)  # ... et la même, échelle des rotations corrigée
        self._turned = 0.0  # rad depuis le dernier recalage
        self._still = 0  # mesures successives sans avancer

    def pose(self, odometry: Pose) -> Pose:
        """Pose dans la carte correspondant à une odométrie récente."""
        return compose(self.offset, odometry)

    @property
    def offset(self) -> Pose:
        """Repère de l'odométrie brute -> repère de la carte."""
        return compose(compose(self.correction, self._fixed), inverse(self._raw)) if self._raw else self.correction

    # --- Mesures ---

    def add(self, sample: Sample) -> None:
        if self._raw is None:
            self._raw = self._fixed = sample.pose
        dx, dy, turn = compose(inverse(self._raw), sample.pose)
        self._raw = sample.pose
        if sample.gyro:
            turn *= 1 - self.scale
            self._turned += turn
        self._fixed = compose(self._fixed, (dx, dy, turn))
        sample = replace(sample, pose=self._fixed)
        if self.window:
            last = self.window[-1].pose
            step = math.hypot(sample.pose[0] - last[0], sample.pose[1] - last[1])
            turn = abs(wrap(sample.pose[2] - last[2]))
            self._still = self._still + 1 if step < 0.025 and turn < math.radians(3) else 0
            if self._still >= STILL_SAMPLES:
                return
            self._travel += step + 0.25 * turn
        self.window.append(sample)
        self.version += 1
        if self._travel > WINDOW:
            self._close()

    def mark_hole(self, odometry: Pose, sensor: int) -> None:
        """Bord de trou vu par un capteur de sol, prolongé de chaque côté : un bord n'est jamais un point isolé."""
        a, pose = self._cliff_angles[sensor], self.pose(odometry)
        for side in np.arange(-HOLE_EDGE, HOLE_EDGE + 0.01, RES):
            x, y, _ = compose(pose, (CLIFF_RADIUS * math.cos(a) - side * math.sin(a),
                                     CLIFF_RADIUS * math.sin(a) + side * math.cos(a), 0))
            self._mark(self.marks, x, y)

    def mark_bump(self, odometry: Pose, direction: float) -> None:
        """Obstacle touché sans avoir été vu, dans la direction donnée du repère robot."""
        for a in (-0.35, 0.0, 0.35):
            x, y, _ = compose(self.pose(odometry), (0.15 * math.cos(direction + a), 0.15 * math.sin(direction + a), 0))
            self._mark(self.bumps, x, y)

    def _mark(self, layer: np.ndarray, x: float, y: float) -> None:
        i, j = cell(y), cell(x)
        if 1 <= i < SIZE - 1 and 1 <= j < SIZE - 1 and not layer[i, j]:
            layer[i, j] = True
            self.version += 1

    # --- Recalage ---

    def _points(self) -> np.ndarray:
        """Échos proches de la fenêtre, dans le repère de l'odométrie."""
        out = []
        for s in self.window:
            if abs(s.turn_rate) > MAX_TURN_RATE:
                continue
            r = np.array(s.ranges)
            ok = (r > 0) & (r < MATCH_RANGE)
            x = self._mount[0, ok] + r[ok] * np.cos(self._angles[ok])
            y = self._mount[1, ok] + r[ok] * np.sin(self._angles[ok])
            c, si = math.cos(s.pose[2]), math.sin(s.pose[2])
            out.append(np.stack((s.pose[0] + c * x - si * y, s.pose[1] + si * x + c * y), axis=1))
        return np.concatenate(out) if out else np.empty((0, 2))

    def _likelihood(self, box: tuple[slice, slice]) -> np.ndarray:
        """1 sur un mur connu, décroît jusqu'à 0 à trois cases."""
        wall = self.log[box] > OCCUPIED
        field = np.zeros(wall.shape, np.float32)
        for radius, value in ((3.0, 0.15), (2.0, 0.4), (1.0, 0.75), (0.0, 1.0)):
            field[dilate(wall, radius)] = value
        return field

    def _match(self) -> None:
        points = self._points()
        if len(points) < 25:
            return
        pivot = points.mean(axis=0)  # rotation autour du nuage : translation et cap se découplent
        local = points - pivot
        cx, cy, ch = self.correction
        c, s = math.cos(ch), math.sin(ch)
        base = np.array([cx + c * pivot[0] - s * pivot[1], cy + s * pivot[0] + c * pivot[1]])
        reach = np.abs(local).sum(axis=1).max() + 0.4
        i0, j0 = max(0, cell(base[1] - reach)), max(0, cell(base[0] - reach))
        box = slice(i0, min(SIZE, cell(base[1] + reach) + 1)), slice(j0, min(SIZE, cell(base[0] + reach) + 1))
        field = self._likelihood(box)
        h, w = field.shape

        def score(dx: np.ndarray, dy: np.ndarray, turn: float) -> np.ndarray:
            a = ch + turn
            x = base[0] + local[:, 0] * math.cos(a) - local[:, 1] * math.sin(a)
            y = base[1] + local[:, 0] * math.sin(a) + local[:, 1] * math.cos(a)
            # Interpolation bilinéaire : indispensable sous la taille d'une case.
            u = (x[None] + dx[:, None]) / RES + SIZE // 2 - 0.5 - j0
            v = (y[None] + dy[:, None]) / RES + SIZE // 2 - 0.5 - i0
            j, i = np.floor(u).astype(int), np.floor(v).astype(int)
            fu, fv = u - j, v - i
            j, i = np.clip(j, 0, w - 2), np.clip(i, 0, h - 2)
            value = ((1 - fv) * ((1 - fu) * field[i, j] + fu * field[i, j + 1])
                     + fv * ((1 - fu) * field[i + 1, j] + fu * field[i + 1, j + 1]))
            return value.mean(axis=1)

        if all(s.gyro for s in self.window):  # d'autant plus sûr que l'échelle est connue et que le robot a peu tourné
            sigma_turn = math.hypot(SIGMA_TURN, 2 * math.sqrt(self._scale_var) * self._turned)
        else:
            sigma_turn = SIGMA_TURN_WHEELS
        best = (0.0, 0.0, 0.0)
        start = value = float(score(np.zeros(1), np.zeros(1), 0.0)[0])
        for step, turn_step in ((0.04, math.radians(1.2)), (0.015, math.radians(0.4))):
            bx, by, bt = best
            grid = np.arange(-3, 4) * step
            dx, dy = (g.ravel() for g in np.meshgrid(bx + grid, by + grid))
            for k in range(-3, 4):
                turn = bt + k * turn_step
                # Le rappel vers l'odométrie tranche quand la géométrie ne dit rien (long mur).
                prior = (dx * dx + dy * dy) / SIGMA_XY**2 + (turn / sigma_turn) ** 2
                total = score(dx, dy, turn) - PRIOR * prior
                m = int(total.argmax())
                if total[m] > value + 1e-6:
                    value, best = float(total[m]), (float(dx[m]), float(dy[m]), turn)
        dx, dy, turn = best
        # Trop peu d'échos sur des murs connus : zone nouvelle, on garde l'odométrie.
        if value < 0.35 or value - start < MIN_GAIN:
            return
        a = wrap(ch + turn)
        c, s = math.cos(a), math.sin(a)
        self.correction = (base[0] + dx - c * pivot[0] + s * pivot[1], base[1] + dy - s * pivot[0] - c * pivot[1], a)
        self.matches += 1
        if all(s.gyro for s in self.window):
            self._learn_scale(turn)
        self._turned = 0.0

    def _learn_scale(self, turn: float) -> None:
        gain = self._scale_var * self._turned / (self._scale_var * self._turned**2 + SCALE_NOISE**2)
        self.scale -= gain * turn
        self._scale_var *= 1 - gain * self._turned

    def _close(self) -> None:
        self._match()
        for k in range(0, len(self.window), CHUNK):
            self._integrate(self.log, self.window[k:k + CHUNK])
        np.clip(self.log, -LOG_MAX, LOG_MAX, out=self.log)
        self.window, self._travel = [], 0.0
        self.version += 1

    def _integrate(self, log: np.ndarray, samples: list[Sample]) -> None:
        """Espace libre le long des faisceaux, obstacle à leur extrémité."""
        samples = [s for s in samples if abs(s.turn_rate) <= MAX_TURN_RATE]
        if not samples:
            return
        poses = np.array([compose(self.correction, s.pose) for s in samples])
        ranges = np.repeat(np.array([s.ranges for s in samples]), 3, axis=1)  # [n, 72]
        a = poses[:, 2:3] + self._ray_angles
        ca, sa = np.cos(a), np.sin(a)
        c, s_ = np.cos(poses[:, 2:3]), np.sin(poses[:, 2:3])
        x0 = poses[:, 0:1] + c * self._ray_mount[0] - s_ * self._ray_mount[1]  # départ des rayons
        y0 = poses[:, 1:2] + s_ * self._ray_mount[0] + c * self._ray_mount[1]

        clear = np.where(ranges > 0, ranges - 0.07, np.where(ranges == NO_ECHO, EMPTY, -1.0))
        keep = self._steps[None, None] < clear[..., None]
        x = (x0[..., None] + ca[..., None] * self._steps)[keep]
        y = (y0[..., None] + sa[..., None] * self._steps)[keep]
        self._accumulate(log, x, y, np.full(len(x), -0.10))

        hit = (ranges > 0) & (ranges < MAX_HIT)
        weight = 0.55 / (1 + 1.5 * ranges)
        self._accumulate(log, (x0 + ca * ranges)[hit], (y0 + sa * ranges)[hit], weight[hit])

    @staticmethod
    def _accumulate(log: np.ndarray, x: np.ndarray, y: np.ndarray, weight: np.ndarray) -> None:
        j = np.floor(x / RES).astype(int) + SIZE // 2
        i = np.floor(y / RES).astype(int) + SIZE // 2
        ok = (i >= 0) & (i < SIZE) & (j >= 0) & (j < SIZE)
        if not ok.any():
            return
        i, j, weight = i[ok], j[ok], weight[ok]
        i0, j0, h, w = i.min(), j.min(), int(np.ptp(i)) + 1, int(np.ptp(j)) + 1
        log[i0:i0 + h, j0:j0 + w] += np.bincount((i - i0) * w + j - j0, weight, h * w).reshape(h, w).astype(np.float32)

    # --- Résultat ---

    def grid(self) -> np.ndarray:
        """Carte à jour, fenêtre en cours comprise : UNKNOWN, FREE, WALL ou HOLE."""
        log = self.log.copy()
        for k in range(0, len(self.window), CHUNK):
            self._integrate(log, self.window[k:k + CHUNK])
        out = np.full(log.shape, UNKNOWN, np.uint8)
        out[log < -0.3] = FREE
        out[(log > OCCUPIED) | self.bumps] = WALL
        out[self.marks] = HOLE
        return out


def bounds(grid: np.ndarray, *points: tuple[float, float], margin: int = 10) -> tuple[int, int, int, int]:
    """Plus petit rectangle (i0, i1, j0, j1) couvrant la partie connue et les points donnés."""
    rows, cols = np.nonzero(grid.any(axis=1))[0], np.nonzero(grid.any(axis=0))[0]
    i = [int(v) for v in (rows[0], rows[-1])] if len(rows) else []
    j = [int(v) for v in (cols[0], cols[-1])] if len(cols) else []
    i += [cell(y) for _, y in points] or [SIZE // 2]
    j += [cell(x) for x, _ in points] or [SIZE // 2]
    return (max(0, min(i) - margin), min(SIZE, max(i) + margin + 1),
            max(0, min(j) - margin), min(SIZE, max(j) + margin + 1))
