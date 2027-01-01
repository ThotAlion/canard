"""Serveur aiohttp : page de pilotage, API, télémétrie WebSocket, caméras."""
from __future__ import annotations

import asyncio
import json
import logging
import pathlib
from urllib.parse import urlsplit

from aiohttp import WSMsgType, web

from . import __version__
from .cameras import Camera
from .control import MODES, Controller, Refused

log = logging.getLogger(__name__)
WEB = pathlib.Path(__file__).parent / "web"
TELEMETRY_PERIOD = 0.05

CONTROLLER = web.AppKey("controller", Controller)
CAMERAS = web.AppKey("cameras", dict)
SOCKETS = web.AppKey("sockets", set)


@web.middleware
async def same_origin(request: web.Request, handler):
    """Une page d'un autre site ne doit pas pouvoir piloter le robot."""
    origin = request.headers.get("Origin")
    is_command = request.method != "GET" or request.path == "/ws"
    if is_command and origin and urlsplit(origin).netloc != request.host:
        raise web.HTTPForbidden(text="origine refusée")
    return await handler(request)


def execute(ctl: Controller, msg: dict) -> None:
    """Commande commune à l'API REST et au WebSocket."""
    kind = msg.get("type")
    if kind == "cmd_vel":
        ctl.set_velocity(msg.get("vx", 0), msg.get("vy", 0), msg.get("wz", 0))
    elif kind == "mode":
        ctl.set_mode(msg.get("mode"))
    elif kind == "estop":
        ctl.emergency_stop()
    elif kind == "estop_reset":
        ctl.reset_estop()
    elif kind == "goto":
        ctl.go_to(msg.get("x"), msg.get("y"))
    elif kind == "settings":
        ctl.configure({k: v for k, v in msg.items() if k != "type"})
    elif kind == "settings_reset":
        ctl.configure(None)
    elif kind in ("map_reset", "odometry_reset"):
        ctl.reset_map()
    else:
        raise ValueError(f"commande inconnue : {kind!r}")


def state(app: web.Application) -> dict:
    data = app[CONTROLLER].telemetry()
    data["cameras"] = {n: {"online": c.online, "fps": round(c.fps, 1)} for n, c in app[CAMERAS].items()}
    return data


async def index(_request):
    return web.FileResponse(WEB / "index.html")


async def get_status(request):
    return web.json_response(state(request.app))


async def get_settings(request):
    ctl = request.app[CONTROLLER]
    return web.json_response({"version": ctl.settings_version, "groups": ctl.settings.describe()},
                             headers={"Cache-Control": "no-store"})


async def get_map(request):
    data = request.app[CONTROLLER].mapper.map
    if data is None:
        raise web.HTTPServiceUnavailable(text="carte pas encore prête")
    return web.json_response(data, headers={"Cache-Control": "no-store"})


async def get_info(request):
    ctl = request.app[CONTROLLER]
    lim = ctl.cfg.limits
    return web.json_response({
        "version": __version__, "firmware": ctl.link.firmware, "modes": MODES,
        "max_linear": lim.max_linear, "max_angular": lim.max_angular,
        "cameras": list(request.app[CAMERAS])})


async def post_command(request):
    kind = request.match_info["kind"]
    try:
        body = await request.json() if request.can_read_body else {}
        if not isinstance(body, dict):
            raise ValueError("objet JSON attendu")
        execute(request.app[CONTROLLER], {**body, "type": kind})
    except Refused as e:
        return web.json_response({"error": str(e)}, status=409)
    except (ValueError, TypeError) as e:
        return web.json_response({"error": str(e)}, status=400)
    return web.json_response({"ok": True})


async def websocket(request):
    ws = web.WebSocketResponse(heartbeat=5)
    await ws.prepare(request)
    request.app[SOCKETS].add(ws)

    async def push():
        while not ws.closed:
            await ws.send_json({"type": "telemetry", **state(request.app)})
            await asyncio.sleep(TELEMETRY_PERIOD)

    task = asyncio.create_task(push())
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                body = json.loads(msg.data)
                if not isinstance(body, dict):
                    raise ValueError("objet JSON attendu")
                execute(request.app[CONTROLLER], body)
            except (ValueError, TypeError, Refused) as e:
                await ws.send_json({"type": "error", "error": str(e)})
    finally:
        task.cancel()
        request.app[SOCKETS].discard(ws)
    return ws


def camera_of(request) -> Camera:
    camera = request.app[CAMERAS].get(request.match_info["name"])
    if camera is None:
        raise web.HTTPNotFound(text="caméra inconnue")
    return camera


async def snapshot(request):
    camera = camera_of(request)
    if not camera.online:
        raise web.HTTPServiceUnavailable(text="caméra hors ligne")
    return web.Response(body=camera.frame, content_type="image/jpeg", headers={"Cache-Control": "no-store"})


async def stream(request):
    camera = camera_of(request)
    response = web.StreamResponse(headers={
        "Content-Type": "multipart/x-mixed-replace; boundary=frame", "Cache-Control": "no-store"})
    await response.prepare(request)
    sent = -1
    try:
        while True:
            if camera.count != sent and (jpeg := camera.frame):
                sent = camera.count
                await response.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
            await asyncio.sleep(0.02)
    except ConnectionError:
        return response


async def close_sockets(app):
    for ws in list(app[SOCKETS]):
        await ws.close()


def create_app(controller: Controller, cameras: dict[str, Camera]) -> web.Application:
    app = web.Application(middlewares=[same_origin], client_max_size=16 * 1024)
    app[CONTROLLER], app[CAMERAS], app[SOCKETS] = controller, cameras, set()
    app.on_shutdown.append(close_sockets)
    app.add_routes([
        web.get("/", index),
        web.get("/api/status", get_status),
        web.get("/api/info", get_info),
        web.get("/api/map", get_map),
        web.get("/api/settings", get_settings),
        web.post("/api/{kind}", post_command),
        web.get("/ws", websocket),
        web.get("/camera/{name}/stream", stream),
        web.get("/camera/{name}/snapshot.jpg", snapshot),
    ])
    return app
