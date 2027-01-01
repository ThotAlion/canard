"""python -m canard [--config fichier.json]"""
import argparse
import logging

from aiohttp import web

from .cameras import Camera
from .config import Config
from .control import Controller
from .drive import Drive
from .sensor_link import SensorLink
from .server import create_app


def main() -> None:
    args = argparse.ArgumentParser(description="Programme embarqué CANARD")
    args.add_argument("--config", help="fichier JSON (voir config.py)")
    cfg = Config.load(args.parse_args().config)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    link = SensorLink(cfg.sensor_port, cfg.sensor_baud)
    controller = Controller(cfg, link, Drive(cfg))
    cameras = {name: Camera(name, source) for name, source in cfg.cameras.items()}
    link.start()
    controller.start()
    for camera in cameras.values():
        camera.start()
    try:
        web.run_app(create_app(controller, cameras), host=cfg.http_host, port=cfg.http_port,
                    access_log=None, print=None, shutdown_timeout=1)
    finally:
        for camera in cameras.values():
            camera.stop()
        controller.stop()
        link.stop()


if __name__ == "__main__":
    main()
