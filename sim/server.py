"""Serveur aiohttp du simulateur : vue 3D, état vrai, flux des caméras virtuelles."""
from __future__ import annotations

import asyncio
import math
import pathlib

from aiohttp import web

from .cameras import CameraRenderer
from .physics import Physics
from .world import SIZE_X, SIZE_Y, STARTS

HERE = pathlib.Path(__file__).resolve().parent
PHYSICS = web.AppKey("physics", Physics)
CAMERAS = web.AppKey("cameras", CameraRenderer)
SOCKETS = web.AppKey("sockets", set)
ROBOT_URL = web.AppKey("robot_url", str)
PROGRAM = web.AppKey("program", object)
VIEW_PERIOD = 1 / 30


async def index(_request):
    return web.FileResponse(HERE / "web" / "index.html")


async def scene(request):
    return web.json_response({**request.app[PHYSICS].scene(), "robot_url": request.app[ROBOT_URL]})


async def get_state(request):
    return web.json_response(request.app[PHYSICS].state())


async def set_pose(request):
    """Replace le robot ; sans argument, au point de départ."""
    try:
        body = await request.json() if request.can_read_body else {}
        x, y, heading = (float(body.get(k, v)) for k, v in zip(("x", "y", "heading"), STARTS[request.app[PHYSICS].world]))
        if not (0.13 <= x <= SIZE_X - 0.13 and 0.13 <= y <= SIZE_Y - 0.13 and math.isfinite(heading)):
            raise ValueError("position hors de l'appartement")
    except (ValueError, TypeError, AttributeError) as e:
        return web.json_response({"error": str(e)}, status=400)
    request.app[PHYSICS].place(x, y, heading)
    return web.json_response({"ok": True})


def command(handler):
    """Lit le corps JSON ; une valeur invalide donne un code 400."""
    async def wrapped(request):
        try:
            result = handler(request, await request.json())
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as e:
            return web.json_response({"error": repr(e)}, status=400)
        return web.json_response(result or {"ok": True})
    return wrapped


@command
def set_faults(request, body):
    """Défauts à injecter ; une clé absente reste inchangée.

    dead [i...]        télémètres muets (0-7 couronne, 8-13 sol)
    uart_cut bool      liaison Pi / carte capteurs débranchée
    servo_bus_cut bool bus moteurs débranché
    hang true          programme de la carte capteurs bloqué
    gyro_dead bool     centrale inertielle muette
    cameras_off [nom]  caméras débranchées
    servo {id, temperature, error, scale} ; scale 1.01 = roue 1 % plus petite que prévu
    """
    physics = request.app[PHYSICS]
    known = {"dead", "uart_cut", "servo_bus_cut", "hang", "gyro_dead", "cameras_off", "servo"}
    if set(body) - known:
        raise ValueError(f"défauts connus : {sorted(known)}")
    if "dead" in body:
        dead = [int(i) for i in body["dead"]]
        if any(not 0 <= i < 14 for i in dead):
            raise ValueError("indice de capteur entre 0 et 13")
        physics.dead = dead
    if "uart_cut" in body:
        physics.uart_cut = bool(body["uart_cut"])
    if "servo_bus_cut" in body:
        physics.bus.cut = bool(body["servo_bus_cut"])
    if "hang" in body:
        physics.hang = bool(body["hang"])
    if "gyro_dead" in body:
        physics.gyro_dead = bool(body["gyro_dead"])
    if "cameras_off" in body:
        physics.cameras_off = set(body["cameras_off"])
    if "servo" in body:
        servo = physics.servos[int(body["servo"]["id"]) - 1]
        servo.temperature = int(body["servo"].get("temperature", 31))
        servo.hardware_error = int(body["servo"].get("error", 0))
        servo.scale = float(body["servo"].get("scale", 1.0))


@command
def set_battery(request, body):
    """{"motor": charge, "it": charge}, de 0 à 1."""
    physics = request.app[PHYSICS]
    for name, battery in (("motor", physics.motor_battery), ("it", physics.it_battery)):
        if name in body:
            battery.charge = min(1.0, max(0.0, float(body[name])))


@command
def control_program(request, body):
    """{"action": "kill" | "suspend" | "resume"} sur le programme du Raspberry Pi."""
    program = request.app[PROGRAM]
    targets = program.processes()  # recherche lente : avant de dater l'action
    t = request.app[PHYSICS].time
    program.act(body["action"], targets)
    return {"t": t}


@command
def record(request, body):
    """{"start": true} puis {"stop": "fichier.npz"}."""
    physics = request.app[PHYSICS]
    if body.get("start"):
        physics.record_start()
        return {"t": physics.time}
    return {"images": physics.record_stop(body["stop"])}


async def get_events(request):
    since = float(request.query.get("since", 0))
    return web.json_response([e for e in list(request.app[PHYSICS].events) if e[0] >= since])


async def websocket(request):
    ws = web.WebSocketResponse(heartbeat=5)
    await ws.prepare(request)
    request.app[SOCKETS].add(ws)

    async def push():
        physics = request.app[PHYSICS]
        while not ws.closed:
            await ws.send_json({**physics.state(), "bodies": physics.bodies()})
            await asyncio.sleep(VIEW_PERIOD)

    task = asyncio.create_task(push())
    try:
        async for _ in ws:
            pass
    finally:
        task.cancel()
        request.app[SOCKETS].discard(ws)
    return ws


async def camera(request):
    renderer, name = request.app[CAMERAS], request.match_info["name"]
    if name not in ("left", "right"):
        raise web.HTTPNotFound()
    response = web.StreamResponse(headers={"Content-Type": "multipart/x-mixed-replace; boundary=frame"})
    await response.prepare(request)
    sent = 0
    try:
        while True:
            if name in request.app[PHYSICS].cameras_off:
                return response  # caméra débranchée : le flux se termine
            if renderer.count != sent and name in renderer.frames:
                sent, jpeg = renderer.count, renderer.frames[name]
                await response.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
            await asyncio.sleep(0.01)
    except ConnectionError:
        return response


async def close_sockets(app):
    for ws in list(app[SOCKETS]):
        await ws.close()


def create_app(physics: Physics, cameras: CameraRenderer, robot_url: str, program) -> web.Application:
    app = web.Application()
    app[PHYSICS], app[CAMERAS], app[SOCKETS], app[ROBOT_URL] = physics, cameras, set(), robot_url
    app[PROGRAM] = program
    app.on_shutdown.append(close_sockets)
    app.add_routes([
        web.get("/", index),
        web.get("/api/scene", scene),
        web.get("/api/state", get_state),
        web.post("/api/pose", set_pose),
        web.post("/api/faults", set_faults),
        web.post("/api/battery", set_battery),
        web.post("/api/robot", control_program),
        web.post("/api/record", record),
        web.get("/api/events", get_events),
        web.get("/ws", websocket),
        web.get("/camera/{name}", camera),
        web.static("/three", HERE / "node_modules" / "three"),
        web.static("/web", HERE / "web"),
    ])
    return app
