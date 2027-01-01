"""Télémètres ToF : lancer de rayons dans le champ de vue, puis modèle de signal."""
from __future__ import annotations

import math

import mujoco
import numpy as np

from .world import (BEAMS, CLIFF_R, CLIFF_TILT, CLIFF_Z, GEO, RING_R, RING_TILT, RING_Z)

VALID, NO_TARGET = 0, 2


def _directions(yaw: float, pitch: float, offsets: np.ndarray) -> np.ndarray:
    """Rayons autour de l'axe (yaw, pitch) ; `offsets` = écarts (lacet, tangage)."""
    axis = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
    side = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
    up = np.cross(axis, side)
    rays = axis + np.tan(offsets[:, :1]) * side + np.tan(offsets[:, 1:]) * up
    return rays / np.linalg.norm(rays, axis=1, keepdims=True)


class ToF:
    def __init__(self, origin, rays, max_range, cluster, min_signal, noise):
        self.origin = origin  # partagée par les faisceaux d'un même télémètre
        self.rays = rays
        self.max_range, self.cluster, self.min_signal, self.noise = max_range, cluster, min_signal, noise

    def interpret(self, dist: np.ndarray, cosine: np.ndarray, rng) -> tuple[int, int]:
        """Distance du premier groupe d'échos assez fort (mm) et statut."""
        # Listes Python : plus rapides que numpy pour une dizaine de rayons.
        hits = sorted((d, abs(c) / max(d, 0.02) ** 2) for d, c in zip(dist.tolist(), cosine.tolist())
                      if 0 < d < self.max_range)
        groups = []  # (force, distance moyenne) du groupe qui commence à chaque écho
        for i, (first, _) in enumerate(hits):
            total = weighted = 0.0
            for d, signal in hits[i:]:
                if d > first + self.cluster:
                    break
                total, weighted = total + signal, weighted + signal * d
            groups.append((total, weighted))
        threshold = max(self.min_signal, 0.2 * max((g[0] for g in groups), default=0.0))
        for total, weighted in groups:
            if total >= threshold:
                mean = weighted / total
                sigma = self.noise[0] + self.noise[1] * mean
                return max(0, round(1000 * (mean + sigma * rng.standard_normal()))), VALID
        return 0, NO_TARGET


def build_ring() -> list[ToF]:
    """Rangée du milieu des 8 TMF8820 : un ToF par faisceau.

    Portée de la fiche en intérieur (350 lux) : 5 m sur du blanc, 4,5 m sur du gris à 18 %
    pour les zones de côté. La plus petite des deux est retenue partout.
    """
    grid = np.array([(h, v) for h in np.radians([-3.7, 0, 3.7]) for v in np.radians([-3.6, 0, 3.6])])
    origins = [np.array([RING_R * math.cos(m), RING_R * math.sin(m), RING_Z]) for m in GEO.ring_mounts]
    return [ToF(origins[i // BEAMS], _directions(a, RING_TILT, grid),
                max_range=4.5, cluster=0.10, min_signal=9 / 4.5**2, noise=(0.001, 0.0025))
            for i, a in enumerate(GEO.ring_angles)]


def build_cliff() -> list[ToF]:
    cone = [(0.0, 0.0)] + [(r * math.cos(k), r * math.sin(k)) for r in np.radians([3.5, 7.0])
                           for k in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
    return [ToF(np.array([CLIFF_R * math.cos(a), CLIFF_R * math.sin(a), CLIFF_Z]),
                _directions(a, -(math.pi / 2 - CLIFF_TILT), np.array(cone)),
                max_range=1.2, cluster=0.03, min_signal=8.0, noise=(0.001, 0.005))
            for a in GEO.cliff_angles]


class SensorSuite:
    def __init__(self, model, seed: int = 0):
        self._model = model
        self.ring, self.cliff = build_ring(), build_cliff()
        self._rng = np.random.default_rng(seed)
        self._groups = np.array([1, 0, 0, 0, 0, 0], dtype=np.uint8)  # décor seulement

    def measure(self, data, tofs: list[ToF], position, rotation) -> list[tuple[int, int]]:
        out, k = [], 0
        while k < len(tofs):
            # Les faisceaux d'un même télémètre partent du même point : un seul appel à MuJoCo.
            group = [t for t in tofs[k:k + 3] if t.origin is tofs[k].origin]
            k += len(group)
            local = group[0].rays if len(group) == 1 else np.concatenate([t.rays for t in group])
            rays, n = local @ rotation.T, len(local)
            geomid = np.empty(n, np.int32)
            dist, normal = np.empty(n), np.empty(3 * n)
            mujoco.mj_multiRay(self._model, data, position + rotation @ group[0].origin, rays.ravel(),
                               self._groups, True, -1, geomid, dist, normal, n, group[0].max_range + 0.1)
            cosine = np.einsum("ij,ij->i", rays, normal.reshape(-1, 3))
            start = 0
            for tof in group:
                part = slice(start, start := start + len(tof.rays))
                out.append(tof.interpret(dist[part], cosine[part], self._rng))
        return out

    def layout(self) -> dict:
        """Position et axe de chaque capteur, pour l'affichage."""
        return {name: [{"origin": t.origin.tolist(), "axis": t.rays.mean(axis=0).tolist()} for t in tofs]
                for name, tofs in (("ring", self.ring), ("cliff", self.cliff))}
