"""Boucle physique : MuJoCo, moteurs, capteurs et RP2040 émulé, au même pas de temps."""
from __future__ import annotations

import json
import logging
import math
import os
import pathlib
import subprocess
import threading
import time
from collections import deque

import mujoco
import numpy as np

from .sensors import SensorSuite
from .battery import it_load, it_pack, motor_pack
from .servos import NO_LOAD_SPEED, STALL_TORQUE, ServoBusServer, VirtualXL330
from .world import GEO, STARTS, build_mjcf

log = logging.getLogger(__name__)

HERE = pathlib.Path(__file__).resolve().parent
TICK = 0.005  # s : échange avec le RP2040 et mise à jour des moteurs
# Défauts du gyromètre ICM-42688-P (fiche DS-000347 : ± 0,5 %, ± 0,5 °/s, 0,0028 °/s/√Hz)
GYRO_SCALE, GYRO_ZERO, GYRO_NOISE = 1.004, 0.3, 0.028
BACK_EMF = STALL_TORQUE / NO_LOAD_SPEED
GEAR_FRICTION = 0.03  # N·m, hypothèse (courant à vide non documenté)
RECORD_TICKS = 8  # une image toutes les 40 ms : 25 images/s


class SensorBoard:
    """Processus Node qui exécute le .uf2 réel."""

    def __init__(self, firmware: pathlib.Path, uart_port: int):
        self._proc = subprocess.Popen(
            ["node", str(HERE / "emulator" / "emu.mjs"), str(firmware), str(uart_port)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def advance(self, message: dict) -> dict:
        try:
            self._proc.stdin.write(json.dumps(message) + "\n")
            self._proc.stdin.flush()
            line = self._proc.stdout.readline()
        except OSError:
            line = ""
        if not line:
            raise RuntimeError("l'émulateur RP2040 s'est arrêté")
        return json.loads(line)

    def close(self) -> None:
        self._proc.kill()


class Physics:
    def __init__(self, firmware: pathlib.Path, uart_port: int, servo_port: int, world: str = "appartement"):
        self.world = world
        self.model = mujoco.MjModel.from_xml_string(build_mjcf(world))
        self.data = mujoco.MjData(self.model)
        self.sensors = SensorSuite(self.model)
        self.lock = threading.RLock()  # protège data et l'état ci-dessous
        self.time = 0.0
        self.motor_en = False
        self.board_load = 0.0
        self.realtime = 1.0
        self.ring = self.cliff = []
        self.motor_battery, self.it_battery = motor_pack(), it_pack()
        # Défauts injectables pour les essais
        self.dead: list[int] = []
        self.uart_cut = self.hang = self.gyro_dead = False
        self.cameras_off: set[str] = set()
        self.board = {"frames": 0, "age": []}
        self._reset_age = False
        self._rng = np.random.default_rng(1)
        self._attitude = np.eye(3)  # du châssis au pas précédent
        self.events: deque[tuple[float, str, object]] = deque(maxlen=2000)
        self._moving_goal = False
        self._touched: dict[str, float] = {}
        self._record: list | None = None
        self.collisions = 0
        self._touching = False
        self._last_touch = -1.0
        self.fallen = False
        self.failed = False

        m = self.model
        self._chassis = m.body("chassis").id
        self._hull = m.geom("hull").id
        self._wheels = [m.body(f"wheel_{i}").id for i in range(3)]
        self._wheel_q = [m.jnt_qposadr[m.joint(f"wheel_{i}").id] for i in range(3)]
        self._wheel_v = [m.jnt_dofadr[m.joint(f"wheel_{i}").id] for i in range(3)]
        self._board = SensorBoard(firmware, uart_port)
        self.servos = [VirtualXL330(i + 1, offset) for i, offset in enumerate((0.7, 2.9, 5.1))]
        self.bus = ServoBusServer(servo_port, self.servos, lambda: self.time)
        self._running = True
        for i in range(3):
            self.model.dof_frictionloss[self._wheel_v[i]] = GEAR_FRICTION
        self.place(*STARTS[world])
        self._thread = threading.Thread(target=self._run, name="physics", daemon=True)

    def place(self, x: float, y: float, heading: float) -> None:
        """Pose le robot à l'arrêt."""
        with self.lock:
            self.data.qvel[:] = 0
            self.data.qpos[:7] = (x, y, self._floor(x, y) + 0.002, math.cos(heading / 2), 0, 0, math.sin(heading / 2))
            mujoco.mj_forward(self.model, self.data)
            self._attitude = self.data.xmat[self._chassis].reshape(3, 3).copy()  # le gyromètre ne voit pas ce saut
            self.fallen = self._touching = False
            self.collisions, self._last_touch = 0, -1.0
            self._touched.clear()

    def _floor(self, x: float, y: float) -> float:
        """Hauteur du sol le plus haut sous le robot (tapis, plaque) ; 0 au-dessus d'un trou."""
        group, geom = np.array([1, 0, 0, 0, 0, 0], np.uint8), np.empty(1, np.int32)
        down, height = np.array([0.0, 0, -1]), 0.0
        for r, a in [(0, 0), *((GEO.wheel_offset, math.radians(30 * k)) for k in range(12))]:
            start = np.array([x + r * math.cos(a), y + r * math.sin(a), 0.03])
            d = mujoco.mj_ray(self.model, self.data, start, down, group, 1, -1, geom, None)
            if d > 0:
                height = max(height, 0.03 - d)
        return height

    def start(self) -> None:
        self._thread.start()

    def close(self) -> None:
        self._running = False
        if self._thread.is_alive():
            self._thread.join(2)
        self._board.close()

    def _run(self) -> None:
        substeps = round(TICK / self.model.opt.timestep)
        origin, mark = time.perf_counter() - self.time, (time.perf_counter(), self.time)
        tick = 0
        try:
            while self._running:
                self._tick(tick, substeps)
                tick += 1
                now = time.perf_counter()
                ahead = origin + self.time - now
                if ahead > 0:
                    time.sleep(ahead)
                elif ahead < -0.05:
                    origin -= ahead  # trop de retard : le temps simulé glisse
                if now - mark[0] >= 1:
                    self.realtime = (self.time - mark[1]) / (now - mark[0])
                    mark = (now, self.time)
        except Exception:
            log.exception("simulation arrêtée")
            self.failed = True

    def _tick(self, tick: int, substeps: int) -> None:
        m, d = self.model, self.data
        with self.lock:
            with self.bus.lock:
                powered = self.motor_en and self.motor_battery.charge > 0
                for i, servo in enumerate(self.servos):
                    servo.set_power(powered, self.time)
                    dof = self._wheel_v[i]
                    d.ctrl[i] = STALL_TORQUE * servo.step(self.time, TICK, d.qpos[self._wheel_q[i]], d.qvel[dof])
                    m.dof_damping[dof] = BACK_EMF if servo.torque_on else 0.0
                moving = any(s.torque_on and s.goal for s in self.servos)
            if moving != self._moving_goal:
                self._moving_goal = moving
                self.events.append((self.time, "wheels_goal", int(moving)))
            self.motor_battery.draw(sum(s.power for s in self.servos), TICK)
            self.it_battery.draw(it_load(cameras=2 - len(self.cameras_off), ring=8 - sum(i < 8 for i in self.dead),
                                         cliff=6 - sum(i >= 8 for i in self.dead)), TICK)
            mujoco.mj_step(m, d, substeps)
            self.time += TICK

            position = d.xpos[self._chassis].copy()
            rotation = d.xmat[self._chassis].reshape(3, 3).copy()
            message = {"t": round(self.time, 6), "dead": self.dead, "uart_cut": self.uart_cut,
                       "gyro": self._gyro(rotation), "gyro_dead": self.gyro_dead, "hang": self.hang, "reset_age": self._reset_age,
                       "vbat": [round(1000 * b.voltage) for b in (self.motor_battery, self.it_battery)]}
            self.hang = self._reset_age = False
            self.cliff = message["cliff"] = self.sensors.measure(d, self.sensors.cliff, position, rotation)
            if tick % 4 == 0:
                self.ring = message["ring"] = self.sensors.measure(d, self.sensors.ring, position, rotation)
            touching = any(self._hull in pair for pair in d.contact.geom)
            # Un choc par contact ; les rebonds de moins de 0,5 s n'en font qu'un.
            self.collisions += touching and self.time - self._last_touch > 0.5
            if touching:
                self._last_touch = self.time
            self._touching = touching
            if touching:
                self._log_contacts()
            if not self.fallen and (position[2] < -0.005 or rotation[2, 2] < 0.9):
                self.fallen = True
                self.events.append((self.time, "fall", 1))
            if self._record is not None and tick % RECORD_TICKS == 0:
                self._record.append((
                    self.time, d.qpos.astype(np.float32), [v if s == 0 else -1 for v, s in self.ring],
                    [v if s == 0 else -1 for v, s in self.cliff], self.motor_en,
                    math.hypot(d.qvel[0], d.qvel[1]), self.motor_battery.voltage, self.it_battery.voltage))
        reply = self._board.advance(message)
        if reply["motor_en"] != self.motor_en:
            self.events.append((self.time, "motor_en", int(reply["motor_en"])))
        self.motor_en, self.board_load = reply["motor_en"], reply["load"]
        self.board = {"frames": reply["frames"], "age": reply["age"]}
        self.events.extend((round(t, 5), name, value) for t, name, value in reply["events"])

    def _gyro(self, rotation: np.ndarray) -> float:
        """Vitesse de rotation autour de l'axe vertical du robot, en °/s, telle que la mesure le gyromètre."""
        step = self._attitude.T @ rotation
        self._attitude = rotation
        rate = math.degrees(math.atan2(step[1, 0], step[0, 0])) / TICK
        return round(rate * GYRO_SCALE + GYRO_ZERO + self._rng.normal(0, GYRO_NOISE), 4)

    def _log_contacts(self) -> None:
        """Un événement par objet touché, avec sa hauteur, sa base et sa largeur."""
        m = self.model
        for a, b in self.data.contact.geom:
            if self._hull not in (a, b):
                continue
            g = int(b if a == self._hull else a)
            name = m.geom(g).name or f"{m.material(int(m.geom_matid[g])).name}_{g}"
            if self.time - self._touched.get(name, -1.0) > 0.5:
                half, z = m.geom_size[g], m.geom_pos[g][2]
                box = m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX
                self.events.append((self.time, "contact", {
                    "object": name, "bottom": round(float(z - half[2 if box else 1]), 3),
                    "top": round(float(z + half[2 if box else 1]), 3),
                    "width": round(2 * float(min(half[:2]) if box else half[0]), 3)}))
            self._touched[name] = self.time

    # --- Enregistrement des essais ---

    def record_start(self) -> None:
        with self.lock:
            self._record = []
            self._reset_age = True

    def record_stop(self, path: str) -> int:
        with self.lock:
            rows, self._record = self._record or [], None
        columns = zip(*rows) if rows else [[]] * 8
        names = ("t", "qpos", "ring", "cliff", "motor_en", "speed", "vbat_motor", "vbat_it")
        np.savez_compressed(path, world=self.world, **{n: np.array(c) for n, c in zip(names, columns)})
        return len(rows)

    # --- Lecture de l'état ---

    def state(self) -> dict:
        """État vrai, indépendant de ce que le robot croit."""
        with self.lock:
            d = self.data
            r = d.xmat[self._chassis].reshape(3, 3)
            heading = math.atan2(r[1, 0], r[0, 0])
            return {
                "t": round(self.time, 3),
                "realtime": round(self.realtime, 3),
                "board_load": round(self.board_load, 3),
                "pose": {"x": d.qpos[0], "y": d.qpos[1], "z": d.qpos[2], "heading": heading,
                         "tilt": math.acos(max(-1.0, min(1.0, r[2, 2])))},
                "velocity": {"x": d.qvel[0], "y": d.qvel[1], "wz": d.qvel[5]},
                "wheels": [d.qvel[i] for i in self._wheel_v],
                "motor_en": self.motor_en,
                "batteries": {n: {"voltage": round(b.voltage, 3), "charge": round(b.charge, 5),
                                  "power": round(b.power, 3), "energy": round(b.energy, 5)}
                              for n, b in (("motor", self.motor_battery), ("it", self.it_battery))},
                "currents": [round(s.current, 3) for s in self.servos],
                "board": self.board,
                "collisions": int(self.collisions),
                "touching": self._touching,
                "fallen": bool(self.fallen),
                "ring": self.ring,
                "cliff": self.cliff,
            }

    def bodies(self) -> list[list[float]]:
        """Pose du châssis puis des roues : x y z qw qx qy qz."""
        with self.lock:
            return [np.concatenate((self.data.xpos[b], self.data.xquat[b])).round(5).tolist()
                    for b in (self._chassis, *self._wheels)]

    def scene(self) -> dict:
        """Géométrie complète pour l'affichage WebGL."""
        m = self.model
        d = mujoco.MjData(m)
        mujoco.mj_forward(m, d)
        groups = [self._chassis, *self._wheels]
        geoms = []
        for g in range(m.ngeom):
            body = int(m.geom_bodyid[g])
            while body and body not in groups:
                body = int(m.body_parentid[body])  # galets : solidaires de leur roue
            pos, quat = d.geom_xpos[g].copy(), np.empty(4)
            mujoco.mju_mat2Quat(quat, d.geom_xmat[g])
            if body:
                inv, rel = np.empty(4), np.empty(4)
                mujoco.mju_negQuat(inv, d.xquat[body])
                mujoco.mju_rotVecQuat(pos, pos - d.xpos[body], inv)
                mujoco.mju_mulQuat(rel, inv, quat)
                quat = rel
            geoms.append({
                "type": mujoco.mjtGeom(int(m.geom_type[g])).name.removeprefix("mjGEOM_").lower(),
                "size": m.geom_size[g].tolist(), "pos": pos.tolist(), "quat": quat.tolist(),
                "material": m.material(int(m.geom_matid[g])).name, "name": m.geom(g).name,
                "body": groups.index(body) if body else None})
        return {"geoms": geoms, "sensors": self.sensors.layout()}


def firmware_path() -> pathlib.Path:
    return pathlib.Path(os.environ.get("CANARD_FIRMWARE", HERE.parent / "firmware" / "build" / "canard_sensors.uf2"))
