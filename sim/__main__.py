"""Simulateur CANARD : python -m sim

Lance la physique, la carte capteurs (vrai .uf2 sur RP2040 émulé) et le vrai
programme du Raspberry Pi.
  http://127.0.0.1:8090  vue 3D       http://127.0.0.1:8080  pilotage du robot
"""
import argparse
import json
import logging
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import time

import psutil
from aiohttp import web

from .cameras import CameraRenderer
from .physics import Physics, firmware_path
from .server import create_app
from .world import WORLDS

ROOT = pathlib.Path(__file__).resolve().parent.parent
UART_PORT, SERVO_PORT, HTTP_PORT, ROBOT_PORT = 5101, 5102, 8090, 8080
log = logging.getLogger("sim")


class RobotProgram:
    """Lance `python -m canard` et le relance s'il s'arrête, comme systemd."""

    def __init__(self, config: str) -> None:
        self._config = config
        self._running = True
        self._proc: subprocess.Popen | None = None
        self._thread = threading.Thread(target=self._supervise, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def _supervise(self) -> None:
        while self._running:
            self._proc = subprocess.Popen(
                [sys.executable, "-m", "canard", "--config", self._config],
                cwd=ROOT / "robot")
            self._proc.wait()
            if self._running:
                log.warning("programme du robot arrêté, relance dans 2 s")
                time.sleep(2)

    def processes(self) -> list[psutil.Process]:
        # Sous Windows, le python du venv est un lanceur : viser aussi ses enfants.
        parent = psutil.Process(self._proc.pid)
        return [*parent.children(recursive=True), parent]

    def act(self, action: str, processes: list[psutil.Process]) -> None:
        if action not in ("kill", "suspend", "resume"):
            raise ValueError("action : kill, suspend ou resume")
        for process in processes:
            getattr(process, action)()

    def close(self) -> None:
        self._running = False
        if self._proc and self._proc.poll() is None:
            self.act("kill", self.processes())


def robot_config(offset: int) -> str:
    """Configuration du programme du Pi : seuls les ports changent."""
    path = ROOT / "sim" / "robot_config.json"
    if not offset:
        return str(path)
    text = path.read_text(encoding="utf-8")
    for port in (UART_PORT, SERVO_PORT, HTTP_PORT, ROBOT_PORT):
        text = text.replace(str(port), str(port + offset))
    out = pathlib.Path(tempfile.gettempdir()) / f"canard_robot_{offset}.json"
    out.write_text(json.dumps(json.loads(text)), encoding="utf-8")
    return str(out)


def answers(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def announce(pages: dict[str, int]) -> None:
    """Affiche les adresses quand les pages répondent vraiment."""
    end = time.monotonic() + 60
    while not all(map(answers, pages.values())):
        if time.monotonic() > end:
            log.error("démarrage incomplet après 60 s : voir les messages ci-dessus")
            return
        time.sleep(0.3)
    lines = [f"  {name:20s} http://127.0.0.1:{port}" for name, port in pages.items()]
    print("\n".join(["", "  Prêt. Adresses à ouvrir dans Chrome :", "", *lines, "", "  Ctrl+C pour tout arrêter.", ""]), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulateur CANARD")
    parser.add_argument("--no-robot", action="store_true", help="ne pas lancer le programme du Raspberry Pi")
    parser.add_argument("--world", choices=WORLDS, default="appartement")
    parser.add_argument("--port-offset", type=int, default=0, help="pour lancer plusieurs simulateurs")
    args = parser.parse_args()
    offset = args.port_offset
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    firmware = firmware_path()
    if not firmware.exists():
        sys.exit(f"{firmware} absent : lancez d'abord python firmware/build.py")
    if not (ROOT / "sim" / "node_modules" / "rp2040js").exists():
        sys.exit("Dépendances Node absentes : lancez npm ci dans sim/")

    pages = {"Simulateur (vue 3D)": HTTP_PORT + offset}
    if not args.no_robot:
        pages["Pilotage du robot"] = ROBOT_PORT + offset
    if busy := [port for port in (*pages.values(), UART_PORT + offset, SERVO_PORT + offset) if answers(port)]:
        sys.exit(f"Port {busy[0]} déjà utilisé : le simulateur tourne peut-être déjà dans une autre fenêtre.")

    physics = Physics(firmware, UART_PORT + offset, SERVO_PORT + offset, args.world)
    cameras = CameraRenderer(physics)
    robot = RobotProgram(robot_config(offset))
    try:
        physics.start()
        cameras.start()
        if not args.no_robot:
            robot.start()
        threading.Thread(target=announce, args=(pages,), daemon=True).start()
        web.run_app(create_app(physics, cameras, f"http://127.0.0.1:{ROBOT_PORT + offset}", robot),
                    host="127.0.0.1", port=HTTP_PORT + offset, access_log=None, print=None, shutdown_timeout=1)
    finally:
        robot.close()
        cameras.close()
        physics.close()


if __name__ == "__main__":
    main()
