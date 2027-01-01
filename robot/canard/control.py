"""Boucle de commande à 50 Hz : modes, arrêts, exploration, moteurs."""
from __future__ import annotations

import logging
import math
import os
import subprocess
import threading
import time
from collections import deque

from .config import Config, Limits
from .drive import STOP, Drive, Twist, saturate
from .explore import Explorer
from .gyro import Gyro
from .mapping import Mapper
from .navigate import Navigator
from .safety import SafetyFilter
from .sensor_link import SensorLink
from .settings import Settings
from .slam import RES, SIZE, compose

log = logging.getLogger(__name__)

PERIOD = 0.02
MODES = ("idle", "teleop", "explore", "goto")
MAP_LIMIT = (SIZE // 2 - 20) * RES  # m
SETUP_RETRY = 0.1
SETUP_TIMEOUT = 5.0
SERVO_LOST_TIMEOUT = 0.3
GYRO_WAIT = 1.5  # s d'immobilité au plus, avant le premier départ, pour mesurer le zéro du gyromètre
# Tension à vide d'un élément LiPo -> charge restante
CELL_CHARGE = ((3.30, 0.0), (3.60, 0.10), (3.70, 0.25), (3.80, 0.45), (3.90, 0.62), (4.00, 0.78), (4.20, 1.0))


def charge(voltage: float, cells: int) -> float:
    """Estimation grossière de la charge restante (0 à 1)."""
    v = voltage / cells
    for (v0, c0), (v1, c1) in zip(CELL_CHARGE, CELL_CHARGE[1:]):
        if v < v1:
            return max(0.0, c0 + (c1 - c0) * (v - v0) / (v1 - v0))
    return 1.0


class Refused(Exception):
    """Commande refusée dans l'état actuel."""


def ramp(current: Twist, target: Twist, lim: Settings | Limits, dt: float) -> Twist:
    dx, dy = target.vx - current.vx, target.vy - current.vy
    step, norm = lim.accel_linear * dt, math.hypot(dx, dy)
    k = min(1.0, step / norm) if norm > 0 else 0.0
    dw = lim.accel_angular * dt
    return Twist(current.vx + dx * k, current.vy + dy * k,
                 current.wz + max(-dw, min(dw, target.wz - current.wz)))


class Controller:
    def __init__(self, cfg: Config, link: SensorLink, drive: Drive):
        self.cfg, self.link, self.drive = cfg, link, drive
        self.safety = SafetyFilter(cfg)
        self.explorer = Explorer(cfg)
        self.mapper = Mapper(cfg)
        self.navigator = Navigator(cfg)
        self.gyro = Gyro()
        self.settings = Settings(cfg.limits)
        self.settings_version = 0
        self.mode = "idle"
        self.estop = False
        self.fault: str | None = None
        self.reasons: list[str] = []
        self.command = STOP  # consigne réellement appliquée
        self._teleop = STOP
        self._teleop_time = -math.inf
        self._setup_since: float | None = None
        self._still_until = 0.0
        self._next_setup = 0.0
        self.empty: set[str] = set()  # batteries vides
        self._empty_since: dict[str, float] = {}
        self.periods: deque[float] = deque(maxlen=500)
        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._run, name="control", daemon=True)

    # --- Commandes (appelées par le serveur) ---

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError(f"mode inconnu : {mode!r}")
        if mode == "goto":
            raise Refused("le mode goto demande une destination")
        with self._lock:
            self._enter(mode)

    def go_to(self, x: float, y: float) -> None:
        """Rejoindre un point de la carte."""
        x, y = float(x), float(y)
        if not (abs(x) < MAP_LIMIT and abs(y) < MAP_LIMIT):  # faux aussi pour nan
            raise ValueError("point hors de la carte")
        with self._lock:
            if self.mode != "goto":
                self._enter("goto")
            self.navigator.start((x, y))
            self.mapper.set_goal(self.navigator.goal_id, (x, y))

    def configure(self, changes: dict | None) -> None:
        """Applique des réglages, même en marche ; None remet les valeurs par défaut."""
        with self._lock:
            self.settings = Settings(self.cfg.limits) if changes is None else self.settings.changed(changes)
            self.settings_version += 1
            log.info("réglages : %s", "par défaut" if changes is None else changes)
            for part in (self.safety, self.explorer, self.navigator, self.mapper):
                part.settings = self.settings
            self.mapper.replan()  # le trajet en cours dépend des réglages

    def reset_map(self) -> None:
        """Oublie la carte ; la position actuelle devient l'origine."""
        with self._lock:
            if self.mode == "goto":
                self._enter("idle")
            self.drive.reset_odometry()
            self.mapper.reset()

    def _enter(self, mode: str) -> None:
        if self.estop and mode != "idle":
            raise Refused("arrêt d'urgence verrouillé")
        if self.empty and mode != "idle":
            raise Refused(self._empty_reason())
        log.info("mode %s", mode)
        self.mode = mode
        self.fault = None
        self._teleop = STOP
        self._teleop_time = -math.inf
        self._setup_since = None
        self._still_until = time.monotonic() + GYRO_WAIT
        self.explorer.reset()
        self.navigator.reset()
        self.mapper.clear_goal()

    def set_velocity(self, vx: float, vy: float, wz: float) -> None:
        values = [float(v) for v in (vx, vy, wz)]
        if not all(map(math.isfinite, values)):
            raise ValueError("vitesse non finie")
        with self._lock:
            if self.mode != "teleop":
                raise Refused("le robot n'est pas en mode teleop")
            lim = self.cfg.limits
            t = Twist(*values)
            top = lim.max_linear if t.vx >= abs(t.vy) else lim.max_sideways
            if t.linear > top:
                k = top / t.linear
                t = Twist(t.vx * k, t.vy * k, t.wz)
            self._teleop = Twist(t.vx, t.vy, max(-lim.max_angular, min(lim.max_angular, t.wz)))
            self._teleop_time = time.monotonic()

    def emergency_stop(self) -> None:
        with self._lock:
            log.warning("arrêt d'urgence")
            self.estop = True
            self.mode = "idle"

    def reset_estop(self) -> None:
        with self._lock:
            self.estop = False

    # --- Boucle ---

    def start(self) -> None:
        self.mapper.start()
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        self._thread.join(2)
        self.mapper.stop()

    def _run(self) -> None:
        last = time.monotonic()
        next_tick = last + PERIOD
        while self._running:
            time.sleep(max(0.0, next_tick - time.monotonic()))
            now = time.monotonic()
            next_tick = max(next_tick + PERIOD, now + PERIOD / 4)
            dt, last = now - last, now
            self.periods.append(dt)
            try:
                with self._lock:
                    self._step(now, min(dt, 0.1))
            except Exception:
                # Sans battement de cœur, la carte capteurs coupe les moteurs ;
                # systemd relance le programme, qui repart en idle.
                log.exception("boucle de commande arrêtée")
                logging.shutdown()
                os._exit(1)
        self.link.heartbeat(False)

    def _fail(self, reason: str) -> None:
        log.error("défaut : %s", reason)
        self.fault = reason
        self.mode = "idle"

    def _step(self, now: float, dt: float) -> None:
        sensors = self.link.latest
        fresh = sensors is not None and now - sensors.received <= self.cfg.limits.sensor_timeout
        powered = fresh and sensors.motor_en
        if fresh and not powered and self.drive.ready:
            self.drive.power_lost()

        moving = self.command != STOP or self.drive.measured.linear > 0.005
        self.drive.turn(self.gyro.turn(sensors if fresh else None, moving, now))
        odometry = self.drive.x, self.drive.y, self.drive.heading
        if fresh:
            self._check_batteries(sensors, now)
            turn_rate = sensors.turn_rate if sensors.gyro_ok else self.drive.measured.wz
            self.mapper.feed(odometry, turn_rate, sensors, now)
        if self.mode != "idle":
            self._supervise(fresh, powered, now)
        self.link.heartbeat(self.mode != "idle")
        if self.mode == "idle":
            if self.navigator.active:  # arrêt d'urgence ou défaut en route
                self.navigator.reset()
                self.mapper.clear_goal()
            self.command, self.reasons = STOP, []
            self.drive.update(STOP, dt)
            return

        target = STOP
        if self.drive.ready:
            if self.mode == "teleop":
                if now - self._teleop_time <= self.cfg.limits.command_timeout:
                    target = self._teleop
                else:
                    self.command = STOP  # opérateur perdu : arrêt sans rampe
            elif fresh and self.mode == "goto":
                target = self.navigator.update(
                    self.mapper.route, compose(self.mapper.correction, odometry), sensors, self.command,
                    self.drive.effort, now, lambda direction: self.mapper.bump(odometry, direction))
                if self.navigator.replan:
                    self.navigator.replan = False
                    self.mapper.replan()
            elif fresh:
                target = self.explorer.update(sensors, self.drive.heading, self.command,
                                              self.drive.effort, now)
        if fresh and sensors.gyro_ok and not self.gyro.calibrated and now < self._still_until:
            target = STOP  # partir sans le zéro du gyromètre décalerait toute la carte
        wanted = saturate(ramp(self.command, target, self.settings, dt),
                          self.cfg.geometry, self.cfg.limits.max_wheel)
        # La sécurité passe après la rampe : ses arrêts sont immédiats.
        self.command, self.reasons = self.safety.apply(wanted, sensors, now)
        self.drive.update(self.command, dt)

    def _supervise(self, fresh: bool, powered: bool, now: float) -> None:
        """Mise en route et surveillance des moteurs."""
        lim = self.cfg.limits
        if not self.drive.ready:
            self._setup_since = self._setup_since or now
            if now - self._setup_since > SETUP_TIMEOUT:
                self._fail("moteurs injoignables" if powered else "alimentation moteurs absente")
            elif powered and now >= self._next_setup:
                self._next_setup = now + SETUP_RETRY
                self.drive.try_setup()
            return
        self._setup_since = None
        if self.drive.lost_time > SERVO_LOST_TIMEOUT:
            # Sans carte capteurs, l'alimentation des moteurs est coupée : ils ne répondent plus.
            return self._fail("moteur muet" if fresh else "carte capteurs muette")
        states = [s for s in self.drive.servos if s]
        if any(s.alert for s in states):
            return self._fail("défaut matériel moteur")
        if any(s.temperature > lim.max_temperature for s in states):
            return self._fail("surchauffe moteur")

    def _empty_reason(self) -> str:
        return "batterie vide : " + ", ".join(sorted(self.empty))

    def _check_batteries(self, sensors, now: float) -> None:
        lim = self.cfg.limits
        for name, voltage, low, minimum in (
                ("moteurs", sensors.vbat_motor, lim.motor_battery_low, lim.motor_battery_min),
                ("informatique", sensors.vbat_it, lim.it_battery_low, lim.it_battery_min)):
            if voltage > low:
                self.empty.discard(name)  # rechargée ou remplacée
            if voltage >= minimum:
                self._empty_since.pop(name, None)
            elif now - self._empty_since.setdefault(name, now) > lim.battery_time and name not in self.empty:
                self.empty.add(name)
                self._fail(self._empty_reason())
                if name == "informatique" and self.cfg.poweroff_command:
                    log.warning("extinction du système")
                    subprocess.Popen(self.cfg.poweroff_command)

    def _batteries(self, sensors) -> dict:
        lim = self.cfg.limits
        return {name: {"voltage": v, "charge": charge(v, cells), "low": v < low, "empty": label in self.empty}
                for name, label, v, cells, low in (
                    ("motor", "moteurs", sensors.vbat_motor, 2, lim.motor_battery_low),
                    ("it", "informatique", sensors.vbat_it, 3, lim.it_battery_low))}

    # --- Télémétrie ---

    def telemetry(self) -> dict:
        s, d, n = self.link.latest, self.drive, self.navigator
        now = time.monotonic()
        periods = list(self.periods) or [PERIOD]
        return {
            "mode": self.mode,
            "estop": self.estop,
            "fault": self.fault,
            "reasons": self.reasons,
            "explore_state": self.explorer.state if self.mode == "explore" else None,
            "pose": dict(zip(("x", "y", "heading"), compose(self.mapper.correction, (d.x, d.y, d.heading)))),
            "map_version": self.mapper.version,
            "nav": {"state": n.state, "message": n.message, "goal": n.goal, "path": n.path, "remaining": n.remaining,
                    "algorithm": n.algorithm, "trips": list(n.trips)},
            "settings_version": self.settings_version,
            "motors_ready": d.ready,
            "command": vars(self.command),
            "measured": vars(d.measured),
            "effort": d.effort,
            "odometry": {"x": d.x, "y": d.y, "heading": d.heading, "distance": d.distance},
            "servos": [vars(v) if v else None for v in d.servos],
            "loop": {"mean_ms": 1000 * sum(periods) / len(periods), "max_ms": 1000 * max(periods),
                     "p99_ms": 1000 * sorted(periods)[int(0.99 * (len(periods) - 1))]},
            "batteries": self._batteries(s) if s else None,
            "sensors": None if s is None else {
                "age_ms": 1000 * (now - s.received),
                "firmware": self.link.firmware,
                "motor_en": s.motor_en,
                "faults": s.faults,
                "cliffs": s.cliffs,
                "gyro": {"ok": s.gyro_ok, "rate": s.turn_rate, "bias": self.gyro.bias,
                         "calibrated": self.gyro.calibrated},
                "ring": s.ring,
                "cliff": s.cliff,
                "frames": self.link.frames,
                "lost": self.link.lost,
                "crc_errors": self.link.crc_errors,
            },
        }
