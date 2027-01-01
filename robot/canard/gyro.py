"""Rotation du robot d'après la centrale inertielle de la carte capteurs."""
from __future__ import annotations

import math

from .sensor_link import SensorSnapshot

STILL_RATE = math.radians(1.5)  # rad/s ; au-delà, on tourne le robot à la main
SETTLE = 0.2  # s d'attente après le dernier mouvement
REST_MIN, REST_MAX = 0.4, 20.0  # s de repos pour mesurer le zéro du gyromètre
LEAD_MAX = 0.05  # s


class Gyro:
    """Un gyromètre à l'arrêt n'indique pas exactement zéro, et ce zéro varie avec la température :
    il est remesuré à chaque arrêt du robot."""

    def __init__(self) -> None:
        self.bias = 0.0  # rad/s
        self.calibrated = False
        self._last: tuple[float, float] | None = None  # (temps de la carte, angle)
        self._rest: tuple[float, float] | None = None  # début du repos

    def turn(self, s: SensorSnapshot | None, moving: bool, now: float) -> float | None:
        """Rotation depuis l'appel précédent (rad) ; None si la centrale ne peut pas la donner."""
        if s is None or not s.gyro_ok:
            self._last = self._rest = None
            return None
        t = s.board_ms / 1000
        self._measure_bias(s, t, moving)
        # Prolonger la dernière mesure jusqu'à maintenant : sinon le cap retarde dans les rotations.
        lead = min(max(0.0, now - s.received), LEAD_MAX)
        before, self._last = self._last, (t + lead, s.angle + s.turn_rate * lead)
        if before is None or t + LEAD_MAX < before[0]:  # première mesure, ou carte redémarrée
            return None
        return self._last[1] - before[1] - self.bias * (self._last[0] - before[0])

    def _measure_bias(self, s: SensorSnapshot, t: float, moving: bool) -> None:
        if moving or abs(s.turn_rate) > STILL_RATE or (self._rest and t < self._rest[0] - SETTLE):
            self._rest = None
        elif self._rest is None:
            self._rest = t + SETTLE, s.angle
        elif t <= self._rest[0]:
            self._rest = self._rest[0], s.angle
        elif t - self._rest[0] >= REST_MIN:
            self.bias = (s.angle - self._rest[1]) / (t - self._rest[0])
            self.calibrated = True
            if t - self._rest[0] > REST_MAX:
                self._rest = t, s.angle
