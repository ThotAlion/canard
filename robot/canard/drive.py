"""Base roulante : cinématique, consignes des XL-330, odométrie."""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass

from .config import Config, Geometry
from .dxl import PULSES_PER_TURN, ServoBus, ServoState

log = logging.getLogger(__name__)

EFFORT_TAU = 0.1  # s, filtrage de l'effort
RISE_LINEAR, RISE_ANGULAR, RISE_HOLD = 0.2, 1.0, 0.3  # m/s², rad/s², s : le robot prend de la vitesse


@dataclass(frozen=True)
class Twist:
    """Vitesse dans le repère robot."""
    vx: float = 0.0
    vy: float = 0.0
    wz: float = 0.0

    @property
    def linear(self) -> float:
        return math.hypot(self.vx, self.vy)

    def scaled(self, k: float) -> "Twist":
        return Twist(self.vx * k, self.vy * k, self.wz * k)


STOP = Twist()


def wheel_speeds(t: Twist, g: Geometry) -> tuple[float, ...]:
    """Vitesses de roue (rad/s), positives autour de l'axe dirigé vers l'extérieur."""
    return tuple((math.sin(a) * t.vx - math.cos(a) * t.vy - g.wheel_offset * t.wz) / g.wheel_radius
                 for a in g.wheel_angles)


def body_twist(w: tuple[float, ...], g: Geometry) -> Twist:
    """Inverse de wheel_speeds pour trois roues à 120°."""
    r = g.wheel_radius
    return Twist(2 / 3 * r * sum(math.sin(a) * wi for a, wi in zip(g.wheel_angles, w)),
                 -2 / 3 * r * sum(math.cos(a) * wi for a, wi in zip(g.wheel_angles, w)),
                 -r * sum(w) / 3 / g.wheel_offset)


def saturate(t: Twist, g: Geometry, max_wheel: float) -> Twist:
    peak = max(abs(w) for w in wheel_speeds(t, g))
    return t.scaled(max_wheel / peak) if peak > max_wheel else t


def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def pulses_between(before: int, after: int) -> int:
    """Écart entre deux positions, compteur 32 bits compris."""
    return (after - before + 2**31) % 2**32 - 2**31


class Drive:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        n = len(cfg.servo_ids)
        self._bus: ServoBus | None = None
        self._positions: list[int] | None = None  # dernière lecture complète
        self.servos: list[ServoState | None] = [None] * n
        self.ready = False
        self.lost_time = 0.0  # durée sans réponse complète, moteurs prêts
        self.measured = STOP
        # A, courant moteur dans le sens de la marche ; nul pendant les accélérations, qui en demandent
        # autant qu'un obstacle : on les prendrait pour des chocs.
        self.effort = 0.0
        self._last_command = STOP
        self._rising = 0.0  # s avant de pouvoir juger l'effort
        self.x = self.y = self.heading = self.distance = 0.0
        self._gyro = False  # le cap vient de la centrale inertielle
        self._turned = 0.0  # rotation depuis la dernière lecture des moteurs

    def power_lost(self) -> None:
        """Alimentation coupée : les moteurs devront être reconfigurés."""
        self.ready = False
        self.lost_time = 0.0
        self.measured = STOP
        self.effort = 0.0
        self._positions = None
        self.servos = [None] * len(self.servos)

    def try_setup(self) -> bool:
        """Configure les moteurs ; à rappeler tant que le résultat est faux."""
        try:
            if self._bus is None:
                self._bus = ServoBus(self.cfg.servo_port, self.cfg.servo_baud)
            self.ready = all(self._bus.setup_wheel(i) for i in self.cfg.servo_ids)
        except OSError as e:
            self._drop_bus(e)
        if self.ready:
            log.info("moteurs prêts")
            self.lost_time = 0.0
        return self.ready

    def _drop_bus(self, e: Exception) -> None:
        log.warning("bus moteurs perdu (%s)", e)
        if self._bus:
            self._bus.close()
        self._bus = None
        self.ready = False

    def update(self, command: Twist, dt: float) -> None:
        """Un cycle : lecture des moteurs, odométrie, consignes de vitesse."""
        before, self._last_command = self._last_command, command
        rising = (command.linear - before.linear > RISE_LINEAR * dt
                  or abs(command.wz) - abs(before.wz) > RISE_ANGULAR * dt)
        self._rising = RISE_HOLD if rising else max(0.0, self._rising - dt)
        if not self.ready:
            return
        g = self.cfg.geometry
        try:
            states = [self._bus.read_state(i) for i in self.cfg.servo_ids]
            targets = wheel_speeds(command, g)
            if all(states):
                self.lost_time = 0.0
                self.servos = states
                self._odometry([s.position for s in states])
                self.measured = body_twist(tuple(s.velocity for s in states), g)
                norm = math.hypot(*targets)
                effort = sum(s.current * t for s, t in zip(states, targets)) / norm if norm > 1 and not self._rising else 0.0
                self.effort += (effort - self.effort) * min(1.0, dt / EFFORT_TAU)
                if any(s.watchdog_tripped for s in states):
                    log.warning("chien de garde moteur déclenché : reconfiguration")
                    self.ready = False
                    return
            else:
                self.lost_time += dt
            self._bus.write_velocity(dict(zip(self.cfg.servo_ids, targets)))
        except OSError as e:
            self._drop_bus(e)

    def turn(self, angle: float | None) -> None:
        """Rotation mesurée par la centrale inertielle ; None : en panne, le cap vient alors des roues."""
        self._gyro = angle is not None
        if angle is not None:
            self.heading = wrap(self.heading + angle)
            self._turned += angle

    def _odometry(self, positions: list[int]) -> None:
        # Les positions sont absolues : une lecture manquée ne perd aucun déplacement.
        before, self._positions = self._positions, positions
        if before is None:
            return
        k = 2 * math.pi / PULSES_PER_TURN
        d = body_twist(tuple(k * pulses_between(a, b) for a, b in zip(before, positions)), self.cfg.geometry)
        if not self._gyro:
            self.heading = wrap(self.heading + d.wz)
            self._turned = d.wz
        mid, self._turned = self.heading - self._turned / 2, 0.0
        self.x += d.vx * math.cos(mid) - d.vy * math.sin(mid)
        self.y += d.vx * math.sin(mid) + d.vy * math.cos(mid)
        self.distance += d.linear

    def reset_odometry(self) -> None:
        self.x = self.y = self.heading = self.distance = 0.0
