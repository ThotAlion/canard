"""Vidéo mp4 d'un essai, rendue après coup depuis l'enregistrement.

La caméra suit le robot en permanence. Si un meuble le cache, elle tourne
autour de lui jusqu'à retrouver une vue dégagée. Les murs sont abaissés.
"""
from __future__ import annotations

import bisect
import math
import pathlib
import subprocess

import imageio_ffmpeg
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sim.sensors import build_cliff, build_ring
from sim.world import build_mjcf

WIDTH, HEIGHT, FPS = 1280, 720, 25
DISTANCE, ELEVATION = 1.55, 42.0


def police(taille: int):
    # La police intégrée à Pillow n'a pas les lettres accentuées.
    for nom in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            continue
    raise RuntimeError("aucune police avec accents trouvée (DejaVu Sans, par exemple)")


class Camera:
    """Vue orbitale centrée sur le robot."""

    def __init__(self, model, data):
        self._model, self._data = model, data
        self.azimuth = self._target = 125.0  # direction du regard, degrés
        self.view = mujoco.MjvCamera()
        self._look = None
        self._groups = np.array([1, 0, 0, 0, 0, 0], dtype=np.uint8)

    def _visible(self, look, azimuth: float) -> bool:
        """Vrai si rien ne cache la silhouette du robot : milieu, flancs, haut et bas."""
        return self.masque(look, azimuth) == 0

    def masque(self, look, azimuth: float) -> int:
        """Nombre de points de la silhouette cachés, sur 6."""
        a, e = math.radians(azimuth), math.radians(ELEVATION)
        back = np.array([-math.cos(e) * math.cos(a), -math.cos(e) * math.sin(a), math.sin(e)])
        side, geom, hidden = np.array([-math.sin(a), math.cos(a), 0]), np.empty(1, np.int32), 0
        for z in (0.04, 0.15):
            for w in (-0.12, 0, 0.12):
                start = look + w * side + np.array([0, 0, z])
                d = mujoco.mj_ray(self._model, self._data, start, back, self._groups, 1, -1, geom, None)
                hidden += 0 <= d <= DISTANCE
        return hidden

    def update(self, robot) -> None:
        jump = self._look is None or np.linalg.norm(robot - self._look) > 0.4
        self._look = robot.copy() if jump else self._look + 0.25 * (robot - self._look)
        if not self._visible(robot, self._target):
            for step in range(15, 181, 15):
                free = [s for s in (step, -step) if self._visible(robot, self._target + s)]
                if free:
                    self._target += free[0]
                    break
            else:  # aucune vue parfaite : la moins masquée
                self._target += min(range(0, 360, 15), key=lambda s: self.masque(robot, self._target + s))
        self.azimuth = self._target if jump else self.azimuth + 0.12 * (self._target - self.azimuth)
        self.view.lookat[:] = self._look + np.array([0, 0, 0.05])
        self.view.distance, self.view.azimuth, self.view.elevation = DISTANCE, self.azimuth, -ELEVATION


def _segment(scene, a, b, rgba, width: float) -> None:
    if scene.ngeom >= scene.maxgeom:
        return
    g = scene.geoms[scene.ngeom]
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.zeros(9), np.array(rgba, np.float32))
    mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, width, a, b)
    scene.ngeom += 1


def _beams(scene, tofs, mm, position, rotation, kind: str) -> None:
    for tof, value in zip(tofs, mm):
        start = position + rotation @ tof.origin
        axis = rotation @ (tof.rays.mean(axis=0) / np.linalg.norm(tof.rays.mean(axis=0)))
        if kind == "ring":
            if value < 0:
                continue
            color = (0.85, 0.2, 0.15, 0.8) if value < 150 else (0.95, 0.6, 0.1, 0.6) if value < 400 else (0.05, 0.6, 0.5, 0.45)
            _segment(scene, start, start + axis * value / 1000, color, 0.004)
        else:
            hole = value < 0 or value > 125
            _segment(scene, start, start + axis * (0.15 if hole else value / 1000),
                     (0.9, 0.1, 0.1, 1) if hole else (0.15, 0.4, 0.9, 0.9), 0.004)


class Overlay:
    def __init__(self, titre: str, notes, verdict: str, vitesse_lecture: int):
        self._titre, self._verdict = titre, verdict
        self._times, self._notes = [n[0] for n in notes], [n[1] for n in notes]
        self._speed = vitesse_lecture
        self._big, self._mid, self._small = police(26), police(21), police(17)

    def draw(self, image: Image.Image, t: float, t0: float, row: dict, fin: bool) -> None:
        d = ImageDraw.Draw(image, "RGBA")
        d.rectangle((0, 0, WIDTH, 76), fill=(18, 26, 24, 215))
        d.text((20, 9), self._titre, font=self._big, fill="white")
        i = bisect.bisect_right(self._times, t) - 1
        if i >= 0:
            d.text((20, 43), self._notes[i], font=self._mid, fill=(250, 200, 80))
        if self._speed > 1:
            d.text((WIDTH - 20, 12), f"vidéo accélérée × {self._speed}", font=self._mid, fill="white", anchor="ra")
        d.rectangle((0, HEIGHT - 38, WIDTH, HEIGHT), fill=(18, 26, 24, 215))
        texte = (f"t = {t - t0:6.1f} s     vitesse vraie {row['speed']:.2f} m/s     "
                 f"moteurs {'sous tension' if row['motor_en'] else 'coupés'}     "
                 f"batteries : moteurs {row['vbat_motor']:.1f} V, informatique {row['vbat_it']:.1f} V")
        d.text((20, HEIGHT - 30), texte.replace(".", ","), font=self._small, fill="white")
        if fin:
            color = (20, 120, 80, 235) if self._verdict == "CONFORME" else (180, 40, 30, 235)
            d.rounded_rectangle((WIDTH - 330, 92, WIDTH - 20, 146), 10, fill=color)
            d.text((WIDTH - 175, 119), self._verdict, font=self._big, fill="white", anchor="mm")


def rendre(trace: pathlib.Path, sortie: pathlib.Path, titre: str, notes, verdict: str, acceleration: int = 1) -> int:
    z = np.load(trace)
    n = len(z["t"])
    if not n:
        raise ValueError("enregistrement vide")
    model = mujoco.MjModel.from_xml_string(
        build_mjcf(str(z["world"]), low_walls=True, width=WIDTH, height=HEIGHT, shadows=True))
    data = mujoco.MjData(model)
    chassis = model.body("chassis").id
    columns = {k: z[k] for k in ("t", "qpos", "ring", "cliff", "speed", "motor_en", "vbat_motor", "vbat_it")}
    overlay = Overlay(titre, notes, verdict, acceleration)
    camera, ring, cliff = Camera(model, data), build_ring(), build_cliff()
    ffmpeg = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(sortie)], stdin=subprocess.PIPE)
    options = mujoco.MjvOption()
    options.geomgroup[:] = 1  # le robot est dans le groupe 3, masqué par défaut
    images = 0
    with mujoco.Renderer(model, HEIGHT, WIDTH, max_geom=2000) as renderer:
        for i in range(0, n, acceleration):
            row = {k: v[i] for k, v in columns.items()}
            data.qpos[:] = row["qpos"]
            mujoco.mj_kinematics(model, data)
            mujoco.mj_comPos(model, data)
            mujoco.mj_camlight(model, data)
            position, rotation = data.xpos[chassis].copy(), data.xmat[chassis].reshape(3, 3).copy()
            camera.update(position)
            renderer.update_scene(data, camera.view, options)
            _beams(renderer.scene, ring, row["ring"], position, rotation, "ring")
            _beams(renderer.scene, cliff, row["cliff"], position, rotation, "cliff")
            image = Image.fromarray(renderer.render())
            overlay.draw(image, row["t"], columns["t"][0], row, i > n - 2 * FPS * acceleration)
            ffmpeg.stdin.write(image.tobytes())
            images += 1
        for _ in range(FPS):  # une seconde d'arrêt sur le verdict
            ffmpeg.stdin.write(image.tobytes())
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise RuntimeError("ffmpeg a échoué")
    return images + FPS
