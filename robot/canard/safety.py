"""Filtre de sécurité : dernière étape avant les moteurs, dans tous les modes."""
from __future__ import annotations

import math

from .config import BEAMS, Config, Geometry
from .drive import STOP, Twist, wrap
from .sensor_link import STATUS_FAULT, STATUS_VALID, SensorSnapshot
from .settings import Settings

BEAM_HALF_FOV = math.radians(5.5)
RETREAT_COS = math.cos(math.radians(120))


def echo(geo: Geometry, beam: int, distance: float) -> tuple[float, float]:
    """Direction et distance d'un écho, vues du centre du robot."""
    mount, a = geo.ring_mounts[beam // BEAMS], geo.ring_angles[beam]
    x = geo.ring_radius * math.cos(mount) + distance * math.cos(a)
    y = geo.ring_radius * math.sin(mount) + distance * math.sin(a)
    return math.atan2(y, x), math.hypot(x, y)


def free_travel(angle: float, center: float, hull: float) -> float | None:
    """Trajet libre avant contact avec un point vu à `angle` de la direction de
    déplacement et à `center` du centre ; None s'il n'est pas sur la trajectoire."""
    off_axis = max(0.0, abs(angle) - BEAM_HALF_FOV)
    if off_axis >= math.pi / 2:
        return None
    lateral = center * math.sin(off_axis)
    corridor = hull + 0.02
    if lateral >= corridor:
        return None
    return center * math.cos(off_axis) - math.sqrt(corridor**2 - lateral**2)


class SafetyFilter:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.settings = Settings(cfg.limits)

    def apply(self, cmd: Twist, sensors: SensorSnapshot | None, now: float) -> tuple[Twist, list[str]]:
        """Renvoie la consigne autorisée et les raisons d'une éventuelle réduction."""
        lim, geo = self.cfg.limits, self.cfg.geometry
        if sensors is None or now - sensors.received > lim.sensor_timeout:
            return STOP, ["capteurs muets"]
        if not sensors.ready:
            return STOP, ["capteurs en initialisation"]

        speed = cmd.linear
        if sensors.cliffs:
            # Seul un recul franc (à 120° ou plus) par rapport à chaque trou est permis.
            retreating = speed > 1e-3 and all(
                (cmd.vx * math.cos(a) + cmd.vy * math.sin(a)) / speed <= RETREAT_COS + 1e-6
                for i, a in enumerate(geo.cliff_angles) if sensors.cliffs >> i & 1)
            cmd = Twist(cmd.vx, cmd.vy, 0.0) if retreating else STOP
            if not retreating:
                return cmd, ["trou"]

        reasons = ["trou : recul"] if sensors.cliffs else []
        if speed < 1e-3:
            return cmd, reasons
        heading = math.atan2(cmd.vy, cmd.vx)
        allowed = speed
        for i, (mm, status) in enumerate(sensors.ring):
            if status == STATUS_FAULT:
                if abs(wrap(geo.ring_angles[i] - heading)) <= math.radians(67.5) and allowed > lim.degraded_speed:
                    allowed = lim.degraded_speed
                    reasons.append("télémètre en panne")
            elif status == STATUS_VALID:
                angle, center = echo(geo, i, mm / 1000)
                travel = free_travel(wrap(angle - heading), center, geo.hull_radius)
                if travel is None:
                    continue
                cap = math.sqrt(2 * self.settings.brake * max(0.0, travel - self.settings.stop_distance))
                if cap < allowed:
                    allowed = cap
                    if "obstacle" not in reasons:
                        reasons.append("obstacle")
        k = allowed / speed
        return Twist(cmd.vx * k, cmd.vy * k, cmd.wz), reasons
