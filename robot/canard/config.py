"""Configuration : géométrie du robot, limites, ports matériels."""
from __future__ import annotations

import dataclasses
import json
import math
from dataclasses import dataclass, field


BEAMS = 3  # faisceaux par télémètre de couronne
BEAM_SPREAD = math.radians(11)  # entre deux faisceaux voisins


@dataclass(frozen=True)
class Geometry:
    wheel_radius: float = 0.040
    wheel_offset: float = 0.090  # centre du robot -> point de contact
    wheel_angles: tuple[float, ...] = (math.radians(60), math.radians(180), math.radians(300))
    hull_radius: float = 0.120
    ring_radius: float = 0.119  # position des télémètres
    ring_mounts: tuple[float, ...] = tuple(math.radians(45 * i) for i in range(8))
    # Direction des 24 faisceaux : trois par télémètre, de gauche à droite.
    # À vérifier sur le robot réel : l'ordre s'inverse si le capteur est monté tête en bas.
    ring_angles: tuple[float, ...] = tuple(
        math.radians(45 * i) + (1 - k) * BEAM_SPREAD for i in range(8) for k in range(BEAMS))
    # Entre les axes des roues : face à une roue, un capteur verrait trop tard le coin d'un trou.
    cliff_angles: tuple[float, ...] = tuple(math.radians(30 + 60 * i) for i in range(6))


@dataclass(frozen=True)
class Limits:
    # Maximum des moteurs : à vide sous 5 V, le XL330-M288 plafonne à 10,8 rad/s, moins les frottements.
    # En crabe, la même limite de roue donne 0,40 m/s (voir drive.saturate).
    max_wheel: float = 10.0  # rad/s
    max_linear: float = 0.46  # m/s = max_wheel x wheel_radius / sin 60°
    max_sideways: float = 0.40  # m/s à plus de 45° de l'avant : une roue y est plus proche des trous vus
    max_angular: float = 4.4  # rad/s = max_wheel x wheel_radius / wheel_offset
    accel_linear: float = 1.2  # m/s²
    accel_angular: float = 10.0  # rad/s²
    brake: float = 0.5  # m/s², pour l'approche des obstacles
    brake_goal: float = 1.0  # m/s², pour l'arrivée à destination
    stop_distance: float = 0.06  # m, marge devant la coque
    degraded_speed: float = 0.10  # m/s si un télémètre du secteur est en panne
    command_timeout: float = 0.3  # s
    sensor_timeout: float = 0.2  # s
    max_temperature: int = 60  # °C
    # LiPo : alerte à 3,5 V par élément, arrêt à 3,3 V par élément
    motor_battery_low: float = 7.0  # V, 2S
    motor_battery_min: float = 6.6
    it_battery_low: float = 10.5  # V, 3S
    it_battery_min: float = 9.9
    battery_time: float = 2.0  # s sous le seuil avant d'agir


@dataclass
class Config:
    # « /dev/... » ou « COMx » : port série. « tcp://hôte:port » : pont série/TCP.
    sensor_port: str = "/dev/ttyAMA0"
    sensor_baud: int = 460_800
    servo_port: str = "/dev/ttyAMA3"
    servo_baud: int = 1_000_000
    servo_ids: tuple[int, ...] = (1, 2, 3)
    # « v4l2:/dev/videoN » ou URL d'un flux MJPEG.
    cameras: dict[str, str] = field(default_factory=lambda: {
        "left": "v4l2:/dev/video0", "right": "v4l2:/dev/video2"})
    # Commande d'extinction du système quand la batterie informatique est vide.
    poweroff_command: tuple[str, ...] = ()
    http_host: str = "0.0.0.0"
    http_port: int = 8080
    geometry: Geometry = field(default_factory=Geometry)
    limits: Limits = field(default_factory=Limits)

    @classmethod
    def load(cls, path: str | None) -> "Config":
        if not path:
            return cls()
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        known = {f.name for f in dataclasses.fields(cls)} - {"geometry"}
        if unknown := set(data) - known:
            raise ValueError(f"clés de configuration inconnues : {sorted(unknown)}")
        if "limits" in data:
            data["limits"] = Limits(**data["limits"])
        for key in ("servo_ids", "poweroff_command"):
            if key in data:
                data[key] = tuple(data[key])
        return cls(**data)
