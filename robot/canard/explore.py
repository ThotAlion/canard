"""Exploration autonome réactive : avancer, contourner, reculer devant un trou."""
from __future__ import annotations

import math
import random

from .config import BEAMS, Config
from .drive import Twist, wrap
from .sensor_link import STATUS_VALID, SensorSnapshot
from .settings import Settings

BACKOFF_TIME = 1.5
FAR = 2.0  # m ; au-delà, une direction n'en vaut pas mieux une autre
# Blocage contre un obstacle invisible des télémètres (voir Drive.effort).
BLOCKED_EFFORT = 0.45  # A, hors accélération ; proportionnel au rayon des roues
BLOCKED_TIME = 0.3
PERSONAL_SPACE, PUSH_SPEED = 0.07, 0.08  # m, m/s : s'écarter de ce qui est trop près, même sur le côté


class Explorer:
    def __init__(self, cfg: Config, rng: random.Random | None = None):
        self._cfg = cfg
        self.settings = Settings(cfg.limits)
        self._rng = rng or random.Random()
        self.reset()

    def reset(self) -> None:
        self.state = "drive"
        self._heading: float | None = None  # cap suivi ; au départ, le cap actuel
        self._until = 0.0
        self._slow_since: float | None = None
        self._blocked_since: float | None = None
        self._avoid: float | None = None  # cap absolu du dernier trou ou choc

    def _distance(self, s: SensorSnapshot, i: int) -> float:
        """Obstacle le plus proche devant le télémètre i."""
        i = i % 8 * BEAMS
        return min(mm / 1000 if status == STATUS_VALID else FAR for mm, status in s.ring[i:i + BEAMS])

    def _choose_heading(self, s: SensorSnapshot, heading: float) -> float:
        """Direction dégagée, avec un peu de hasard pour ne pas tourner en rond."""
        def score(i: int) -> float:
            near = min(self._distance(s, i), self._distance(s, i - 1) * 1.4, self._distance(s, i + 1) * 1.4)
            value = min(near, FAR) + self._rng.uniform(0, 0.8)
            absolute = heading + self._cfg.geometry.ring_mounts[i]
            if self._avoid is not None and abs(wrap(absolute - self._avoid)) < math.radians(80):
                value -= 5
            return value
        best = max((i for i in range(1, 8)), key=score)
        return wrap(heading + self._cfg.geometry.ring_mounts[best])

    def _back_off(self, danger: float, now: float) -> None:
        """Reculer à l'opposé du cap absolu `danger`."""
        self._avoid = wrap(danger)
        self.state, self._until = "backoff", now + BACKOFF_TIME
        self._blocked_since = None

    def _push(self, s: SensorSnapshot) -> tuple[float, float]:
        """Vitesse d'éloignement des obstacles trop proches."""
        x = y = 0.0
        for i, a in enumerate(self._cfg.geometry.ring_mounts):
            k = max(0.0, 1 - self._distance(s, i) / PERSONAL_SPACE)
            x, y = x - k * math.cos(a), y - k * math.sin(a)
        n = max(1.0, math.hypot(x, y))
        return PUSH_SPEED * x / n, PUSH_SPEED * y / n

    def update(self, s: SensorSnapshot, heading: float, applied: Twist, effort: float,
               now: float) -> Twist:
        out = self._decide(s, heading, applied, effort, now)
        if self.state == "backoff" or s.cliffs:
            return out
        px, py = self._push(s)
        if self.state == "drive" and (px or py):
            # Garder l'élan, sans la part qui rapproche de l'obstacle.
            n = math.hypot(px, py)
            toward = min(0.0, (out.vx * px + out.vy * py) / n)
            out = Twist(out.vx - toward * px / n, out.vy - toward * py / n, out.wz)
        return Twist(out.vx + px, out.vy + py, out.wz)

    def _decide(self, s: SensorSnapshot, heading: float, applied: Twist, effort: float,
                now: float) -> Twist:
        """`applied` : consigne autorisée par la sécurité au cycle précédent."""
        geo, cfg = self._cfg.geometry, self.settings
        if self._heading is None:
            self._heading = heading
        if s.cliffs:
            hits = [a for i, a in enumerate(geo.cliff_angles) if s.cliffs >> i & 1]
            cx, cy = sum(map(math.cos, hits)), sum(map(math.sin, hits))
            if math.hypot(cx, cy) < 0.1:
                return Twist()  # trous de part et d'autre : aucune issue sûre
            self._back_off(heading + math.atan2(cy, cx), now)
        elif self.state == "drive" and effort > BLOCKED_EFFORT:
            self._blocked_since = self._blocked_since or now
            if now - self._blocked_since > BLOCKED_TIME:
                self._back_off(heading + math.atan2(applied.vy, applied.vx), now)
        else:
            self._blocked_since = None

        if self.state == "backoff":
            if now < self._until:
                away = wrap(self._avoid + math.pi - heading)
                return Twist(cfg.backoff_speed * math.cos(away), cfg.backoff_speed * math.sin(away))
            self._heading = self._choose_heading(s, heading)
            self.state = "turn"

        if self.state == "turn":
            error = wrap(self._heading - heading)
            if abs(error) > math.radians(6):
                return Twist(wz=math.copysign(min(cfg.explore_turn, max(0.4, 2.5 * abs(error))), error))
            self.state, self._slow_since = "drive", None

        if applied.linear < 0.04:
            self._slow_since = self._slow_since or now
        else:
            self._slow_since = None
        stuck = self._slow_since is not None and now - self._slow_since > 1.0
        if self._distance(s, 0) < cfg.explore_front or stuck:
            self._heading = self._choose_heading(s, heading)
            self.state, self._slow_since = "turn", None
            self._avoid = None
            return Twist()
        # Dérive latérale douce pour s'écarter des murs longés.
        side = max(0.0, 0.25 - self._distance(s, 7)) - max(0.0, 0.25 - self._distance(s, 1))
        return Twist(cfg.explore_speed, max(-0.08, min(0.08, side)), wrap(self._heading - heading))
