"""Acquisition MJPEG : caméra USB (v4l2) ou flux HTTP. Aucune recompression."""
from __future__ import annotations

import http.client
import logging
import subprocess
import threading
import time
import urllib.request
from typing import Iterator

log = logging.getLogger(__name__)

WIDTH, HEIGHT, FPS = 640, 480, 15
MAX_FRAME = 2_000_000


def split_jpegs(chunks: Iterator[bytes]) -> Iterator[bytes]:
    """Isole les images JPEG d'un flux, quel que soit son habillage."""
    buf = bytearray()
    for chunk in chunks:
        buf += chunk
        while True:
            start = buf.find(b"\xff\xd8\xff")
            if start < 0:
                del buf[:-2]
                break
            end = buf.find(b"\xff\xd9", start)
            if end < 0:
                if len(buf) > MAX_FRAME:
                    buf.clear()
                break
            yield bytes(buf[start:end + 2])
            del buf[:end + 2]


def _read_v4l2(device: str) -> Iterator[bytes]:
    proc = subprocess.Popen(
        ["v4l2-ctl", "-d", device, f"--set-fmt-video=width={WIDTH},height={HEIGHT},pixelformat=MJPG",
         f"--set-parm={FPS}", "--stream-mmap", "--stream-to=-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while chunk := proc.stdout.read1(65536):
            yield chunk
    finally:
        proc.kill()
        proc.wait()


def _read_http(url: str) -> Iterator[bytes]:
    with urllib.request.urlopen(url, timeout=3) as response:
        while chunk := response.read1(65536):
            yield chunk


class Camera:
    def __init__(self, name: str, source: str):
        self.name, self.source = name, source
        self.frame: bytes | None = None
        self.count = 0
        self.fps = 0.0
        self._last = 0.0
        self._running = True
        self._thread = threading.Thread(target=self._run, name=f"camera-{name}", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    @property
    def online(self) -> bool:
        return self.frame is not None and time.monotonic() - self._last < 2

    def _chunks(self) -> Iterator[bytes]:
        if self.source.startswith("v4l2:"):
            return _read_v4l2(self.source.removeprefix("v4l2:"))
        return _read_http(self.source)

    def _run(self) -> None:
        while self._running:
            try:
                for jpeg in split_jpegs(self._chunks()):
                    now = time.monotonic()
                    if self._last:
                        self.fps += 0.1 * (1 / max(now - self._last, 1e-3) - self.fps)
                    self.frame, self._last = jpeg, now
                    self.count += 1
                    if not self._running:
                        return
                log.warning("caméra %s : flux terminé", self.name)
            except (OSError, http.client.HTTPException) as e:
                log.warning("caméra %s indisponible (%s)", self.name, e)
            self._last = 0.0
            self.fps = 0.0
            time.sleep(1)
