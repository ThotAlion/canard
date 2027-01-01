"""Tests unitaires du programme embarqué (sans simulateur)."""
import asyncio
import dataclasses
import http.client
import math
import pathlib
import random
import struct
import sys
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "robot"))

from canard import dxl, sensor_link as sl  # noqa: E402
from canard.cameras import Camera, split_jpegs  # noqa: E402
from canard.config import Config  # noqa: E402
from canard.control import Controller, Refused, ramp  # noqa: E402
from canard.drive import (STOP, Drive, Twist, body_twist, pulses_between, saturate,  # noqa: E402
                          wheel_speeds)
from canard.explore import Explorer  # noqa: E402
from canard.safety import SafetyFilter  # noqa: E402
from canard.settings import GROUPS, ITEMS, Choice, Settings  # noqa: E402

CFG = Config()
GEO, LIM = CFG.geometry, CFG.limits


def snapshot(cliffs=0, ring=None, received=0.0, ready=True, vbat=(7.6, 11.4)):
    ring = ring or {}
    return sl.SensorSnapshot(received, 0, 0, True, True, ready, cliffs,
                             tuple(ring.get(i, (0, 2)) for i in range(24)), ((78, 0),) * 6, *vbat)


# --- Cinématique ---

@pytest.mark.parametrize("t", [Twist(.2, 0, 0), Twist(0, .2, 0), Twist(0, 0, 1), Twist(-.1, .15, -.7)])
def test_kinematics_round_trip(t):
    b = body_twist(wheel_speeds(t, GEO), GEO)
    assert (b.vx, b.vy, b.wz) == pytest.approx((t.vx, t.vy, t.wz))


def test_saturation_keeps_direction():  # MOB-006
    t = Twist(.25, .1, 2.5)
    s = saturate(t, GEO, LIM.max_wheel)
    assert max(map(abs, wheel_speeds(s, GEO))) == pytest.approx(LIM.max_wheel)
    assert math.atan2(s.vy, s.vx) == pytest.approx(math.atan2(t.vy, t.vx))
    assert s.wz / s.vx == pytest.approx(t.wz / t.vx)


def test_limits_are_the_motor_maximum():  # MOB-004, MOB-005
    peak = lambda t: max(map(abs, wheel_speeds(t, GEO)))
    assert peak(Twist(LIM.max_linear)) == pytest.approx(LIM.max_wheel, rel=0.02)
    assert peak(Twist(wz=LIM.max_angular)) == pytest.approx(LIM.max_wheel, rel=0.02)
    assert LIM.max_wheel < 0.95 * 10.8  # vitesse à vide du XL330-M288


def test_ramp_limits_acceleration():  # MOB-008
    t = ramp(STOP, Twist(.25, 0, 1.5), LIM, 0.02)
    assert t.vx == pytest.approx(LIM.accel_linear * 0.02) and t.wz == pytest.approx(LIM.accel_angular * 0.02)


def test_position_counter_wraps():  # CTL-006
    assert pulses_between(100, 50) == -50
    assert pulses_between(2**31 - 10, -2**31 + 10) == 20


# --- Protocoles ---

def test_dxl_ping_matches_robotis_example():
    assert dxl.encode(1, dxl.PING) == bytes.fromhex("FFFFFD00010300 01194E")


def test_dxl_stuffing_and_noise():
    params = b"\x01\xff\xff\xfd\x02"
    data = b"\x00\xff" + dxl.encode(3, dxl.STATUS, params) + b"\xff\xff\xfd\x00\x01"
    parser = dxl.PacketParser()
    out = [p for b in data for p in parser.feed(bytes((b,)))]
    assert out == [(3, dxl.STATUS, params)]


def test_uart_parser_resynchronises():  # INT-002, INT-003
    rng = random.Random(0)
    good = [sl.encode(sl.MSG_INFO, i, bytes(rng.randbytes(5))) for i in range(50)]
    stream = b"".join(rng.randbytes(rng.randrange(9)) + g for g in good)
    broken = bytearray(sl.encode(1, 0, bytes(50)))
    broken[20] ^= 1
    parser = sl.FrameParser()
    assert not list(parser.feed(bytes(broken)))
    frames = [f for i in range(0, len(stream), 7) for f in parser.feed(stream[i:i + 7])]
    # Du bruit peut imiter un en-tête et retarder une trame, jamais en inventer une.
    frames += list(parser.feed(bytes(80)))
    assert [f[1] for f in frames] == list(range(50))


def test_sensor_frame_decoding():
    payload = struct.pack("<IHBBih", 1234, 1 << 9, 15, 0b10, -90_000, 125) + b"".join(
        struct.pack("<HB", 100 + i, 0) for i in range(30)) + struct.pack("<HH", 7400, 11100)
    s = sl.SensorSnapshot.decode(payload, 1.0)
    assert (s.board_ms, s.faults, s.motor_en, s.ready, s.cliffs) == (1234, 512, True, True, 2)
    assert len(payload) == 108 and s.ring[23] == (123, 0) and s.cliff[0] == (124, 0)
    assert s.gyro_ok and math.degrees(s.angle) == pytest.approx(-90) and math.degrees(s.turn_rate) == pytest.approx(12.5)
    assert (s.vbat_motor, s.vbat_it) == (7.4, 11.1)


def test_jpeg_split():
    a, b = b"\xff\xd8\xff\xe0abc\xff\xd9", b"\xff\xd8\xff\xe0defg\xff\xd9"
    data = b"--frame\r\n\r\n" + a + b"\r\n--frame\r\n" + b
    assert list(split_jpegs(data[i:i + 5] for i in range(0, len(data), 5))) == [a, b]


def test_velocity_packet():  # INT-005 : consigne en unités de 0,229 tr/min
    sent = []
    bus = object.__new__(dxl.ServoBus)
    bus._transport = type("T", (), {"write": staticmethod(sent.append)})
    bus.write_velocity({1: dxl.VELOCITY_UNIT * 300, 2: -dxl.VELOCITY_UNIT})
    (target, instruction, params), = dxl.PacketParser().feed(sent[0])
    assert (target, instruction) == (dxl.BROADCAST, dxl.SYNC_WRITE)
    assert struct.unpack("<HHBiBi", params) == (104, 4, 1, 300, 2, -1)


# --- Sécurité ---

@pytest.fixture
def safety():
    return SafetyFilter(CFG)


def test_stale_sensors_stop(safety):  # SAF-007
    cmd = Twist(.1, 0, 0)
    assert safety.apply(cmd, None, 0)[0] == STOP
    assert safety.apply(cmd, snapshot(), LIM.sensor_timeout + .01)[0] == STOP
    assert safety.apply(cmd, snapshot(), LIM.sensor_timeout - .01)[0] == cmd


@pytest.mark.parametrize("sensor", range(6))
def test_cliff_only_allows_retreat(safety, sensor):  # SAF-002
    away = GEO.cliff_angles[sensor]
    for deg in range(0, 360, 10):
        a = away + math.radians(deg)
        out, _ = safety.apply(Twist(.2 * math.cos(a), .2 * math.sin(a), 1), snapshot(1 << sensor), 0)
        assert out.wz == 0
        assert (out.linear > 0) == (120 <= deg <= 240)


def test_surrounded_by_cliffs_stops(safety):
    assert all(safety.apply(Twist(.2 * math.cos(a), .2 * math.sin(a)), snapshot(0b001001), 0)[0] == STOP
               for a in (0, 1, 2, 3, 4, 5, 6))


def test_obstacle_slows_then_stops(safety):  # SAF-004
    speeds = [safety.apply(Twist(.25), snapshot(ring={1: (mm, 0)}), 0)[0].vx
              for mm in (1000, 100, 80, 60, 20)]
    assert speeds[0] == .25 and speeds == sorted(speeds, reverse=True) and speeds[-1] == 0
    assert safety.apply(Twist(-.25), snapshot(ring={1: (50, 0)}), 0)[0].vx == -.25
    assert safety.apply(Twist(wz=1), snapshot(ring={1: (20, 0)}), 0)[0].wz == 1


def test_broken_ring_sensor_limits_speed(safety):  # SAF-005
    s = snapshot(ring={1: (0, sl.STATUS_FAULT)})
    assert safety.apply(Twist(.25), s, 0)[0].vx == pytest.approx(LIM.degraded_speed)
    assert safety.apply(Twist(-.25), s, 0)[0].vx == -.25


# --- Exploration ---

def test_explorer_starts_along_current_heading():
    out = Explorer(CFG).update(snapshot(), 2.0, STOP, 0.0, 0.0)
    assert out.vx > 0 and out.wz == 0


def test_explorer_backs_off_when_blocked():  # SAF-014
    e, applied = Explorer(CFG, random.Random(0)), Twist(.2)
    outs = [e.update(snapshot(), 1.0, applied, 0.6, i * 0.02) for i in range(50)]
    assert e.state == "backoff" and outs[-1].vx < 0


def test_explorer_moves_away_from_side_obstacle():  # CTL-004
    e = Explorer(CFG)
    for i in range(3):
        out = e.update(snapshot(ring={19: (15, 0)}), 0.0, Twist(.2), 0.0, i * 0.02)
    assert out.vy > 0.03 and out.vx > 0.1  # obstacle à droite : s'écarter à gauche en avançant


def test_explorer_ignores_short_effort():  # MOB-007 : bord de tapis
    e = Explorer(CFG)
    for i in range(100):
        e.update(snapshot(), 0.0, Twist(.2), 0.6 if i % 20 < 10 else 0.1, i * 0.02)
    assert e.state == "drive"


# --- Caméras ---

def test_camera_survives_broken_stream(monkeypatch):  # PER-010
    camera, calls = Camera("left", "http://x"), []

    def chunks():
        calls.append(1)
        if len(calls) == 1:
            raise http.client.IncompleteRead(b"")
        camera.stop()
        yield b"\xff\xd8\xffimage\xff\xd9"

    monkeypatch.setattr(camera, "_chunks", chunks)
    monkeypatch.setattr("canard.cameras.time.sleep", lambda s: None)
    camera._run()
    assert len(calls) == 2 and camera.online


# --- Modes ---

class FakeLink:
    def __init__(self):
        self.latest, self.beats, self.firmware = None, [], None
        self.frames = self.lost = self.crc_errors = 0

    def heartbeat(self, motors):
        self.beats.append(motors)


@pytest.fixture
def ctl():
    c = Controller(CFG, FakeLink(), Drive(CFG))
    c.drive.ready = True
    c.drive.update = lambda command, dt: None
    return c


def step(c, now, **kw):
    c.link.latest = snapshot(received=now, **kw)
    c._step(now, 0.02)


def test_starts_idle_and_refuses_motion(ctl):  # CTL-002
    step(ctl, time.monotonic())
    assert ctl.mode == "idle" and ctl.link.beats == [False]
    with pytest.raises(Refused):
        ctl.set_velocity(.1, 0, 0)


def test_mode_transitions(ctl):  # CTL-001
    now = time.monotonic()
    for i, mode in enumerate(("teleop", "explore", "teleop", "idle", "explore", "idle")):
        ctl.set_mode(mode)
        step(ctl, now + i * 0.02)
        assert ctl.mode == mode and ctl.link.beats[-1] is (mode != "idle")
    with pytest.raises(ValueError):
        ctl.set_mode("vol")


def test_teleop_deadman(ctl):  # SAF-006
    ctl.set_mode("teleop")
    ctl.set_velocity(.2, 0, 0)
    now = time.monotonic()
    for i in range(10):
        step(ctl, now + i * 0.02)
    assert ctl.command.vx > 0.1
    step(ctl, now + 0.35)
    assert ctl.command == STOP  # sans rampe


def test_silent_sensor_board_is_named(ctl):  # SAF-007
    ctl.set_mode("teleop")
    now = time.monotonic()
    step(ctl, now)
    ctl.drive.lost_time = 0.4  # moteurs coupés par la carte, plus aucune trame
    ctl._step(now + 0.5, 0.02)
    assert ctl.fault == "carte capteurs muette" and ctl.mode == "idle"


def test_estop_is_latched(ctl):  # SAF-010
    ctl.set_mode("teleop")
    ctl.emergency_stop()
    step(ctl, time.monotonic())
    assert ctl.link.beats[-1] is False
    with pytest.raises(Refused):
        ctl.set_mode("teleop")
    ctl.reset_estop()
    ctl.set_mode("teleop")


@pytest.mark.parametrize("change, fault", [  # SAF-011
    ({"alert": True}, "défaut matériel moteur"), ({"temperature": 61}, "surchauffe moteur")])
def test_servo_faults(ctl, change, fault):
    state = {"position": 500, "velocity": 0.0, "current": 0.0, "voltage": 5.0, "temperature": 30,
             "alert": False, "watchdog_tripped": False}
    ctl.set_mode("teleop")
    ctl.drive.servos = [dxl.ServoState(**{**state, **change})] * 3
    now = time.monotonic()
    for i in range(5):
        step(ctl, now + i * 0.02)
    assert ctl.fault == fault and ctl.mode == "idle"


@pytest.mark.parametrize("vbat, name", [((6.5, 11.4), "moteurs"), ((7.6, 9.8), "informatique")])
def test_empty_battery(ctl, monkeypatch, vbat, name):  # SAF-012, ENE-007
    launched = []
    monkeypatch.setattr("canard.control.subprocess.Popen", launched.append)
    ctl.cfg = dataclasses.replace(CFG, poweroff_command=("extinction",))
    ctl.set_mode("teleop")
    now = time.monotonic()
    for i in range(95):  # 1,9 s : une chute brève est tolérée
        step(ctl, now + i * 0.02, vbat=vbat)
    assert ctl.mode == "teleop"
    for i in range(95, 110):
        step(ctl, now + i * 0.02, vbat=vbat)
    assert ctl.mode == "idle" and name in ctl.fault
    assert launched == ([("extinction",)] if name == "informatique" else [])
    with pytest.raises(Refused):
        ctl.set_mode("teleop")
    step(ctl, now + 3)  # batterie rechargée
    ctl.set_mode("teleop")


@pytest.mark.parametrize("bad", [("nan", 0, 0), (0, float("inf"), 0), ("x", 0, 0)])
def test_invalid_velocity(ctl, bad):  # IHM-005
    ctl.set_mode("teleop")
    with pytest.raises(ValueError):
        ctl.set_velocity(*bad)
    assert ctl._teleop == STOP


def test_http_api(ctl):  # IHM-005, IHM-006
    from aiohttp.test_utils import TestClient, TestServer
    from canard.server import create_app

    async def run():
        async with TestClient(TestServer(create_app(ctl, {}))) as c:
            assert (await c.post("/api/mode", json={"mode": "teleop"})).status == 200
            assert (await c.post("/api/cmd_vel", json={"vx": .1})).status == 200
            assert (await c.post("/api/cmd_vel", json=[1])).status == 400
            assert (await c.post("/api/cmd_vel", data="{")).status == 400
            assert (await c.post("/api/unknown")).status == 400
            assert (await c.post("/api/estop", headers={"Origin": "http://autre.example"})).status == 403
            assert not ctl.estop
            assert (await c.get("/ws", headers={"Origin": "http://autre.example"})).status == 403
            assert (await c.post("/api/estop")).status == 200
            assert (await c.post("/api/mode", json={"mode": "teleop"})).status == 409
            assert (await c.get("/api/status")).status == 200
            async with c.ws_connect("/ws") as ws:
                assert (await ws.receive_json())["type"] == "telemetry"
    asyncio.run(run())


# --- Carte et navigation ---

import numpy as np  # noqa: E402

from canard import navigate as nav, slam as sm  # noqa: E402
from canard.mapping import Mapper, turn_cost  # noqa: E402

ROOM = (-0.7, 1.7, -0.7, 1.7)  # x0, x1, y0, y1 : murs à portée de recalage (MATCH_RANGE)


def room_ranges(pose):
    out = []
    for i, a in enumerate(GEO.ring_angles):
        mount = pose[2] + GEO.ring_mounts[i // 3]
        x, y = pose[0] + GEO.ring_radius * math.cos(mount), pose[1] + GEO.ring_radius * math.sin(mount)
        c, s = math.cos(pose[2] + a), math.sin(pose[2] + a)
        hits = [((ROOM[1] if c > 0 else ROOM[0]) - x) / c if abs(c) > 1e-9 else 99,
                ((ROOM[3] if s > 0 else ROOM[2]) - y) / s if abs(s) > 1e-9 else 99]
        out.append(min(hits))
    return tuple(r if r < 4 else -1.0 for r in out)


def test_slam_corrects_odometry_drift():  # CTL-008
    slam, true, odom = sm.Slam(GEO), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    for k in range(2400):  # 4 tours d'un carré de 1 m, odométrie fausse de 1 % en cap et 2 % en distance
        turning = k % 150 >= 100
        step = (0, 0, math.radians(1.8)) if turning else (0.01, 0, 0)
        true = sm.compose(true, step)
        odom = sm.compose(odom, (step[0] * 1.02, 0, step[2] * 1.01))
        slam.add(sm.Sample(odom, room_ranges(true), 0.9 if turning else 0.0, gyro=False))
    pose = slam.pose(odom)
    assert math.dist(odom[:2], true[:2]) > 0.15 and math.dist(pose[:2], true[:2]) < 0.10
    assert abs(math.degrees(sm.wrap(pose[2] - true[2]))) < 5 < abs(math.degrees(sm.wrap(odom[2] - true[2])))


def grid_with(*boxes):
    g = np.full((sm.SIZE, sm.SIZE), sm.FREE, np.uint8)
    for x0, x1, y0, y1, value in boxes:
        g[sm.cell(y0):sm.cell(y1), sm.cell(x0):sm.cell(x1)] = value
    return g


@pytest.mark.parametrize("value", [sm.WALL, sm.HOLE])
def test_plan_goes_round_obstacles(value):  # CTL-009, CTL-012
    g = grid_with((1.0, 1.1, -5, 0.5, value))
    costs = nav.CostMap(g, (0, 0), (2, 0))
    path = nav.plan(costs, (0, 0), (2, 0))
    points = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for a, b in zip(path, path[1:]) for t in np.linspace(0, 1, 50)]
    assert path[0] == (0, 0) and path[-1] == (2, 0) and nav.length(path) < 2.8
    assert min(math.hypot(max(1.0 - x, 0, x - 1.1), max(0, y - 0.5)) for x, y in points) > GEO.hull_radius


def test_route_is_published_even_when_starting_against_a_wall():  # CTL-009
    m = Mapper(CFG)
    m._grid = grid_with((0.10, 0.5, -2, 2, sm.WALL), (-0.5, -0.15, -2, 2, sm.WALL))
    m._odometry = (0.01, 0.02, 0.0)
    m._goal = (1, (0.0, 1.5))
    m._plan(0.0, True)
    assert m.route and (m.route.points or m.route.error)


def test_startup_and_board_restart_leave_no_phantom_holes():  # CTL-008
    m = Mapper(CFG)

    def feed(t, board_ms, cliffs):
        m.feed((0.0, 0.0, 0.0), 0.0, dataclasses.replace(snapshot(cliffs, received=t), board_ms=board_ms), t)
        m.step(t)
        return int((m._grid == sm.HOLE).sum())

    assert feed(1.0, 100, 0b111111) == 0  # rien mesuré encore
    assert feed(1.1, 200, 0) == 0
    assert feed(1.2, 50, 0b111111) == 0  # carte capteurs redémarrée
    assert feed(1.3, 150, 0) == 0
    assert feed(1.4, 250, 0b000001) > 0  # vrai trou


def test_navigator_slows_down_near_known_holes():  # CTL-012, SAF-001
    speeds = []
    for holes in (np.empty((0, 2)), np.array([[0.0, 0.3]])):
        n = nav.Navigator(CFG)
        n.start((2.0, 0.0))
        speeds.append(n.update(nav.Route(n.goal_id, ((0.0, 0.0), (2.0, 0.0)), holes=holes), (0.0, 0.0, 0.0), snapshot(), STOP, 0.0, 0.0).vx)
    assert speeds == pytest.approx([LIM.max_linear, Settings().hole_speed])


def test_unseen_piece_of_wall_is_not_a_shortcut():  # CTL-011
    g = grid_with((-1, 3, -2, 2, sm.FREE), (1.0, 1.1, -2, 1.0, sm.WALL), (1.0, 1.1, -0.3, 0.3, sm.UNKNOWN))
    path = nav.plan(nav.CostMap(g, (0, 0), (2, 0)), (0, 0), (2, 0))
    assert max(y for _, y in path) > 1.0  # par le passage connu


def test_last_centimetres_without_turning_back():  # CTL-009 : but dépassé de 7 cm
    n, pose, applied, spin = nav.Navigator(CFG), (0.07, 0.0, 0.0), Twist(0.2), 0.0
    n.start((0.0, 0.0))
    route = nav.Route(n.goal_id, ((0.0, 0.0), (0.0, 0.0)))
    for k in range(300):
        applied = ramp(applied, n.update(route, pose, snapshot(), applied, 0.0, k * 0.02), LIM, 0.02)
        pose = sm.compose(pose, (applied.vx * 0.02, applied.vy * 0.02, applied.wz * 0.02))
        spin = max(spin, abs(pose[2]))
        if not n.active:
            break
    assert n.state == "arrived" and math.hypot(*pose[:2]) < 0.06 and spin < 0.1


def test_turning_back_has_a_cost():  # CTL-011 : pas d'hésitation entre deux trajets voisins
    ahead, behind = [(0.0, 0.0), (1.0, 0.0)], [(0.0, 0.0), (-0.9, 0.0)]
    assert 1.0 + turn_cost(ahead, (0, 0, 0)) < 0.9 + turn_cost(behind, (0, 0, 0))


def test_sideways_speed_is_lower(ctl):  # SAF-001
    ctl.mode = "teleop"
    ctl.set_velocity(1, 0, 0)
    assert ctl._teleop.linear == pytest.approx(LIM.max_linear)
    ctl.set_velocity(-1, 0, 0)
    assert ctl._teleop.linear == pytest.approx(LIM.max_sideways)


def test_beam_without_echo_means_free_space():  # CTL-008, CTL-011
    for value, expected in ((sm.NO_ECHO, sm.FREE), (sm.FAULT, sm.UNKNOWN)):
        slam = sm.Slam(GEO)
        for _ in range(10):
            slam.add(sm.Sample((0.0, 0.0, 0.0), (value,) * 24))
        assert slam.grid()[sm.cell(0), sm.cell(1.0)] == expected


def test_path_keeps_holes_out_of_floor_sensors():  # CTL-012 : sinon, recul sans fin le long du trou
    g = grid_with((1.0, 1.1, -5, 0.5, sm.HOLE))
    path = nav.plan(nav.CostMap(g, (0, 0), (2, 0)), (0, 0), (2, 0))
    points = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for a, b in zip(path, path[1:]) for t in np.linspace(0, 1, 50)]
    assert min(math.hypot(max(1.0 - x, 0, x - 1.1), max(0, y - 0.5)) for x, y in points) > sm.CLIFF_RADIUS


def test_unreachable_goals_are_refused():  # CTL-012
    g = grid_with((1, 3, 1, 3, sm.WALL), (1.5, 2.5, 1.5, 2.5, sm.FREE))
    costs = nav.CostMap(g, (0, 0), (2, 2))
    with pytest.raises(nav.Unreachable):
        nav.plan(costs, (0, 0), (2, 2))
    with pytest.raises(nav.Unreachable):  # au milieu d'un mur épais
        nav.reachable_goal(nav.CostMap(grid_with((1, 3, 1, 3, sm.WALL)), (0, 0), (2, 2)), (2, 2))


def test_navigator_keeps_head_forward():  # CTL-009, CTL-010
    n, pose, applied = nav.Navigator(CFG), (0.0, 0.0, math.radians(170)), STOP
    n.start((1.0, 1.0))
    route = nav.Route(n.goal_id, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0)))
    for k in range(1500):
        applied = ramp(applied, n.update(route, pose, snapshot(), applied, 0.0, k * 0.02), LIM, 0.02)
        assert applied.vy == 0 and applied.vx >= 0  # jamais en crabe ni en marche arrière
        pose = sm.compose(pose, (applied.vx * 0.02, 0, applied.wz * 0.02))
        if n.state == "arrived":
            break
    assert math.dist(pose[:2], (1, 1)) < 0.06 and k * 0.02 < 16


def test_navigator_backs_off_from_hole():  # CTL-012
    n = nav.Navigator(CFG)
    n.start((1.0, 0.0))
    route = nav.Route(n.goal_id, ((0.0, 0.0), (1.0, 0.0)))
    n.update(route, (0, 0, 0), snapshot(), STOP, 0.0, 0.0)
    assert n.update(route, (0, 0, 0), snapshot(cliffs=1), Twist(.2), 0.0, 0.02).vx < 0
    n.update(route, (0, 0, 0), snapshot(), STOP, 0.0, 3.0)
    assert n.state == "planning" and n.replan
    assert n.update(route, (0, 0, 0), snapshot(), STOP, 0.0, 3.02) == STOP  # l'ancienne route n'est pas reprise


def test_goto_mode(ctl):  # CTL-009, IHM-009
    with pytest.raises(Refused):
        ctl.set_mode("goto")
    for bad in (float("nan"), 1e6):
        with pytest.raises(ValueError):
            ctl.go_to(bad, 0)
    ctl.go_to(1, 0)
    ctl.mapper.step(0.0)
    now = time.monotonic()
    for i in range(20):
        step(ctl, now + i * 0.02)
    assert ctl.mode == "goto" and ctl.command.vx > 0.1 and ctl.command.vy == 0
    ctl.emergency_stop()
    step(ctl, now + 1)
    assert not ctl.navigator.active and ctl.command == STOP
    with pytest.raises(Refused):
        ctl.go_to(1, 0)


def test_map_is_published():  # IHM-008
    import base64
    m = Mapper(CFG)
    for k in range(80):
        s = dataclasses.replace(snapshot(received=k * .05, ring={i: (int(1000 * r), 0) for i, r in enumerate(room_ranges((k * .01, 0, 0)))}))
        m.feed((k * .01, 0.0, 0.0), 0.0, s, k * .05)
    m.step(0.0)
    cells = np.frombuffer(base64.b64decode(m.map["cells"]), np.uint8).reshape(m.map["height"], m.map["width"])
    assert (cells == sm.FREE).sum() > 100 and (cells == sm.WALL).sum() > 10


def test_acceleration_is_not_a_shock():  # SAF-014 : un faux choc inscrit un mur sur la carte
    d, state = Drive(CFG), {"position": 0, "velocity": 0.0, "voltage": 5.0, "temperature": 30, "alert": False, "watchdog_tripped": False}
    signs = [math.copysign(1, w) if abs(w) > 1e-6 else 0 for w in wheel_speeds(Twist(1), GEO)]
    d._bus = type("B", (), {"read_state": lambda self, i: dxl.ServoState(**state, current=0.8 * signs[i - 1]),
                            "write_velocity": lambda self, v: None})()
    d.ready, command = True, STOP
    while command.vx < 0.45:
        command = ramp(command, Twist(0.46), LIM, 0.02)
        d.update(command, 0.02)
        assert d.effort == 0
    for _ in range(50):  # vitesse constante et fort courant : le robot pousse vraiment un obstacle
        d.update(command, 0.02)
    assert d.effort > 0.45


def test_first_start_waits_for_gyro_zero(ctl):  # CTL-014
    ctl.set_mode("explore")
    now, zero = time.monotonic(), math.radians(0.3)
    moved = None
    for k in range(80):
        t = now + k * 0.02
        ctl.link.latest = gyro_snapshot(t, zero * k * 0.02, zero)
        ctl._step(t, 0.02)
        if ctl.command != STOP and moved is None:
            moved = k * 0.02
            assert ctl.gyro.bias == pytest.approx(zero, rel=0.05)
    assert 0.4 < moved < 1.0


# --- Centrale inertielle ---

from canard.gyro import Gyro  # noqa: E402


def gyro_snapshot(t, angle, rate, ok=True):
    return dataclasses.replace(snapshot(received=t), board_ms=round(1000 * t), angle=angle, turn_rate=rate, gyro_ok=ok)


def test_gyro_zero_is_measured_at_rest():  # PER-011
    g, zero, total = Gyro(), math.radians(0.3), 0.0
    for k in range(150):  # 3 s à l'arrêt
        t = k * 0.02
        g.turn(gyro_snapshot(t, zero * t, zero), False, t)
    assert g.calibrated and g.bias == pytest.approx(zero, rel=0.02)
    for k in range(150, 3150):  # 60 s de marche en tournant à 0,5 rad/s
        t = k * 0.02
        total += g.turn(gyro_snapshot(t, zero * t + 0.5 * (t - 3), zero + 0.5), True, t)
    assert total == pytest.approx(0.5 * 60, abs=math.radians(0.5) + 0.01)


def test_gyro_zero_ignores_robot_turned_by_hand():  # PER-011
    g = Gyro()
    for k in range(200):
        g.turn(gyro_snapshot(k * 0.02, 0.5 * k * 0.02, 0.5), False, k * 0.02)
    assert g.bias == 0 and not g.calibrated


def test_gyro_failure_and_board_restart():  # PER-011
    g = Gyro()
    g.turn(gyro_snapshot(10.0, 5.0, 0.0), True, 10.0)
    assert g.turn(gyro_snapshot(10.02, 5.1, 0.0), True, 10.02) == pytest.approx(0.1)
    assert g.turn(gyro_snapshot(10.04, 5.1, 0.0, ok=False), True, 10.04) is None
    assert g.turn(gyro_snapshot(10.06, 9.0, 0.0), True, 10.06) is None  # reprise sans saut
    assert g.turn(gyro_snapshot(10.08, 9.1, 0.0), True, 10.08) == pytest.approx(0.1)
    assert g.turn(gyro_snapshot(0.1, 0.0, 0.0), True, 10.1) is None  # carte redémarrée


def test_heading_comes_from_gyro_or_wheels():  # CTL-006
    d = Drive(CFG)
    pulses = 1000  # les trois roues dans le même sens : rotation pure
    d._odometry([0, 0, 0])
    d.turn(0.2)
    d._odometry([pulses] * 3)
    assert d.heading == pytest.approx(0.2)
    d.turn(None)  # centrale en panne
    d._odometry([2 * pulses] * 3)
    turn = body_twist((2 * math.pi * pulses / dxl.PULSES_PER_TURN,) * 3, GEO).wz
    assert d.heading == pytest.approx(0.2 + turn)


# --- Réglages ---

def test_default_settings_are_those_of_the_campaign():  # IHM-010 : changer une valeur ici impose de rejouer la campagne
    s = Settings(LIM)
    assert {k: getattr(s, k) for k in ITEMS if not k.startswith("qp_")} == {
        "teleop_speed": 0.46, "teleop_turn": 2.2, "explore_speed": 0.20, "explore_turn": 1.2, "explore_front": 0.30,
        "turn_speed": 4.4, "drive_speed": 0.46, "drive_turn": 4.4, "hole_speed": 0.15, "touch_up_speed": 0.04,
        "backoff_speed": 0.10, "accel_linear": 1.2, "accel_angular": 10.0, "brake_goal": 1.0, "clearance": 0.165,
        "unknown_cost": 4.0, "replan_gain": 3.0, "algorithm": "pursuit", "turn_first": 50.0, "turn_done": 12.0,
        "lookahead": 0.20, "pursuit_gain": 4.0, "stop_distance": 0.06, "brake": 0.5}


def test_every_setting_is_explained():  # IHM-010
    options = [o for i in ITEMS.values() if isinstance(i, Choice) for o in i.options]
    assert all(len(item.help) > 40 for item in [*ITEMS.values(), *options])
    for group in Settings(LIM).describe():
        for i in group["items"]:
            assert "options" in i or i["min"] <= i["default"] <= i["max"]
    assert sum(len(g.items) for g in GROUPS) == len(ITEMS)


@pytest.mark.parametrize("bad", [{"drive_speed": 0.47}, {"drive_speed": float("nan")}, {"drive_speed": "0.2"}, {"drive_speed": True},
                                 {"stop_distance": 0.05}, {"brake": 0.6}, {"algorithm": "mpc"}, {"inconnu": 1}])
def test_invalid_setting_changes_nothing(ctl, bad):  # IHM-005, IHM-010 : les limites de sécurité ne se relâchent pas
    with pytest.raises(ValueError):
        ctl.configure({"explore_speed": 0.3, **bad})
    assert ctl.settings.explore_speed == 0.20 and ctl.settings_version == 0


def test_settings_follow_the_configured_limits():
    s = Settings(dataclasses.replace(LIM, max_linear=0.15))
    assert s.drive_speed == s.explore_speed == 0.15


def test_settings_apply_while_moving(ctl):  # IHM-010
    ctl.set_mode("explore")
    now = time.monotonic()
    for i in range(40):
        step(ctl, now + i * 0.02)
    assert ctl.command.vx == pytest.approx(0.20)
    ctl.configure({"explore_speed": 0.10})
    for i in range(40, 80):
        step(ctl, now + i * 0.02)
    assert ctl.command.vx == pytest.approx(0.10)
    ctl.configure(None)
    assert ctl.explorer.settings.explore_speed == 0.20


def test_settings_api(ctl):  # IHM-005, IHM-006, IHM-010
    from aiohttp.test_utils import TestClient, TestServer
    from canard.server import create_app

    async def run():
        async with TestClient(TestServer(create_app(ctl, {}))) as c:
            async def value():
                groups = (await (await c.get("/api/settings")).json())["groups"]
                return next(i["value"] for g in groups for i in g["items"] if i["key"] == "algorithm")
            assert await value() == "pursuit"
            assert (await c.post("/api/settings", json={"algorithm": "qp"})).status == 200
            assert await value() == "qp"
            assert (await c.post("/api/settings", json={"algorithm": ["qp"]})).status == 400
            assert (await c.post("/api/settings", json={"algorithm": "pursuit"}, headers={"Origin": "http://autre.example"})).status == 403
            assert await value() == "qp"
            assert (await c.post("/api/settings_reset")).status == 200
            assert await value() == "pursuit"
    asyncio.run(run())


# --- Programmation quadratique ---

from canard import qp  # noqa: E402
from canard.trajectory import optimise  # noqa: E402


@pytest.mark.parametrize("limit, top, accel", [(9.0, 0.50, 0.66), (0.46, 0.46, 0.74)])
def test_qp_solves_the_readme_example(limit, top, accel):  # avancer de 1 m en 3 s, le plus doucement possible
    n, dt = 150, 3 / 150
    d = (np.eye(n + 1)[1:] - np.eye(n + 1)[:-1]) / dt
    A = np.vstack([np.eye(n + 1), np.full(n + 1, dt)])
    low, high = np.append(np.zeros(n + 1), 1.0), np.append(np.full(n + 1, limit), 1.0)
    high[[0, n]] = 0
    v = qp.solve(2 * dt * d.T @ d, np.zeros(n + 1), A, low, high)
    assert v.sum() * dt == pytest.approx(1) and v.max() == pytest.approx(top, abs=0.005)
    assert np.abs(d @ v).max() == pytest.approx(accel, abs=0.015)


def test_qp_reports_impossible_problems():
    with pytest.raises(qp.NoSolution):  # x ≥ 1 et x ≤ 0
        qp.solve(np.eye(1), np.zeros(1), np.ones((2, 1)), np.array([1.0, -np.inf]), np.array([np.inf, 0.0]))


NO_HOLES = np.empty((0, 2))
BEND = (1.0, 1.1, -5, 0.5)


def bend_trajectory(holes=NO_HOLES, **changes):
    costs = nav.CostMap(grid_with((*BEND, sm.WALL)), (0, 0), (2, 0))
    settings = Settings(LIM).changed(changes)
    return costs, settings, optimise(costs, nav.plan(costs, (0, 0), (2, 0)), 0.0, holes, nav.HOLE_NEAR, CFG, settings)


def test_trajectory_respects_corridor_and_motors():  # CTL-015
    costs, s, t = bend_trajectory()
    assert tuple(t.points[0]) == pytest.approx((0, 0)) and tuple(t.points[-1]) == pytest.approx((2, 0))
    assert math.isfinite(costs.path_cost([tuple(p) for p in t.points]))
    for v, k in zip(t.speed, t.curvature):
        assert max(map(abs, wheel_speeds(Twist(v, 0, v * k), GEO))) <= LIM.max_wheel + 1e-3
        assert v <= s.drive_speed + 1e-6 and v * v * abs(k) <= s.qp_lateral + 1e-3
    assert np.abs(np.diff(t.speed**2) / 2 / np.diff(t.s)).max() <= LIM.accel_linear + 1e-3


def test_trajectory_slows_down_before_a_known_hole():  # CTL-012, CTL-015
    _, s, t = bend_trajectory(holes=np.array([[1.05, 1.0]]), drive_speed=0.4)
    near = np.hypot(*(t.points - (1.05, 1.0)).T) < nav.HOLE_NEAR
    assert near.any() and t.speed[near].max() <= s.hole_speed + 1e-6


def drive_to(goal, heading, algorithm):
    """Trajet complet dans un décor à un virage, moteurs parfaits."""
    m, n, s = Mapper(CFG), nav.Navigator(CFG), Settings(LIM).changed({"algorithm": algorithm})
    m.settings = n.settings = s
    m._grid = grid_with((*BEND, sm.WALL))
    n.start(goal)
    m._goal, pose, applied = (n.goal_id, goal), (0.0, 0.0, heading), STOP
    for k in range(1500):
        m._odometry = pose
        if k % 20 == 0:
            m._plan(k * 0.02, False)
        applied = saturate(ramp(applied, n.update(m.route, pose, snapshot(), applied, 0.0, k * 0.02), s, 0.02), GEO, LIM.max_wheel)
        assert n.state == "touch-up" or applied.vy == 0 and applied.vx >= 0
        pose = sm.compose(pose, (applied.vx * 0.02, applied.vy * 0.02, applied.wz * 0.02))
        assert math.hypot(max(BEND[0] - pose[0], 0, pose[0] - BEND[1]), max(0, pose[1] - BEND[3])) > GEO.hull_radius
        if not n.active:
            break
    return n, math.dist(pose[:2], goal)


@pytest.mark.parametrize("algorithm", ["pursuit", "qp"])
@pytest.mark.parametrize("heading", [0.0, 3.0])
def test_both_algorithms_reach_the_goal(algorithm, heading):  # CTL-009, CTL-010, CTL-015
    n, error = drive_to((2.0, 0.0), heading, algorithm)
    assert n.state == "arrived" and error < 0.06
    assert n.trips[-1]["algorithms"] == [algorithm] and n.trips[-1]["distance"] > 2


def test_goal_under_the_robot_with_qp():  # CTL-015 : A* ne renvoie alors qu'un point
    n, error = drive_to((0.01, 0.01), 0.0, "qp")
    assert n.state == "arrived" and error < 0.06


def test_pursuit_takes_over_when_qp_fails(monkeypatch):  # CTL-015
    def fail(*args):
        raise qp.NoSolution("essai")
    monkeypatch.setattr("canard.mapping.optimise", fail)
    n, error = drive_to((2.0, 0.0), 0.0, "qp")
    assert n.state == "arrived" and n.trips[-1]["algorithms"] == ["pursuit"]
