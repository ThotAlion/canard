"""Rendu hors écran des deux caméras du robot, en JPEG."""
from __future__ import annotations

import io
import logging
import threading
import time

import mujoco
from PIL import Image

from .physics import Physics

log = logging.getLogger(__name__)
WIDTH, HEIGHT, FPS = 640, 480, 12
NAMES = ("left", "right")


class CameraRenderer:
    def __init__(self, physics: Physics):
        self._physics = physics
        self.frames: dict[str, bytes] = {}
        self.count = 0
        self._running = True
        self._thread = threading.Thread(target=self._run, name="cameras", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def close(self) -> None:
        self._running = False
        if self._thread.is_alive():
            self._thread.join(2)

    def _run(self) -> None:
        # Le contexte OpenGL appartient à ce thread.
        model = self._physics.model
        data = mujoco.MjData(model)
        try:
            renderer = mujoco.Renderer(model, HEIGHT, WIDTH)
        except Exception:
            log.exception("rendu des caméras impossible")
            return
        next_frame = time.perf_counter()
        while self._running:
            with self._physics.lock:
                data.qpos[:] = self._physics.data.qpos
            mujoco.mj_kinematics(model, data)
            mujoco.mj_camlight(model, data)
            for name in NAMES:
                if name in self._physics.cameras_off:
                    continue
                renderer.update_scene(data, camera=name)
                buffer = io.BytesIO()
                Image.fromarray(renderer.render()).save(buffer, "JPEG", quality=80)
                self.frames[name] = buffer.getvalue()
            self.count += 1
            next_frame = max(next_frame + 1 / FPS, time.perf_counter())
            time.sleep(max(0.0, next_frame - time.perf_counter()))
        renderer.close()
