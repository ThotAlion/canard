"""Modèle MuJoCo : appartement test de 60 m² et robot CANARD.

Appartement de 10,0 x 6,0 m (x vers l'est, y vers le nord, origine au sud-ouest) :

    y=6 ┌───────────────┬─────────┬──────┐
        │               │ chambre │ SdB ▒│  ▒ douche encastrée (-6 cm)
        │    séjour     ├──   ────┴─  ───┤
        │   + cuisine       couloir    ▓▓│  ▓ escalier descendant
        │               ├──   ────┬─  ───┤
        │               │ bureau  │cell.■│  ■ trappe ouverte
    y=0 └───────────────┴─────────┴──────┘
"""
from __future__ import annotations

import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "robot"))
from canard.config import BEAMS, Geometry  # noqa: E402

GEO = Geometry()
SIZE_X, SIZE_Y = 10.0, 6.0
WALL_H, WALL_T, DOOR_H = 2.5, 0.08, 2.05
STARTS = {"appartement": (2.5, 3.1, 0.0), "banc": (3.0, 3.0, 0.0)}

STAIRS = (8.9, 10.0, 2.54, 3.66)
SHOWER = (9.2, 10.0, 5.2, 6.0)
HATCH = (9.0, 9.6, 0.4, 1.0)
HOLES = (STAIRS, SHOWER, HATCH)

ROOMS = [  # nom, x0, x1, y0, y1, matériau
    ("sejour", 0, 5, 0, 6, "wood"),
    ("couloir", 5, 10, 2.5, 3.7, "wood"),
    ("chambre", 5, 7.9, 3.7, 6, "wood"),
    ("sdb", 7.9, 10, 3.7, 6, "tile"),
    ("bureau", 5, 7.9, 0, 2.5, "wood"),
    ("cellier", 7.9, 10, 0, 2.5, "concrete"),
]

# Robot
WHEEL_R = GEO.wheel_radius
ROLLER_B = 0.008  # rayon d'un galet
ROLLER_A = math.sqrt(WHEEL_R * ROLLER_B)  # galbe : la roue reste ronde au contact
N_ROLLERS = 12
RING_R, RING_Z, RING_TILT = GEO.ring_radius, 0.105, math.radians(5.5)
CLIFF_R, CLIFF_Z, CLIFF_TILT = 0.112, 0.060, math.radians(52)
BATTERY_MASS_MOTOR, BATTERY_MASS_IT = 0.25, 0.52  # kg
CAMERA_X, CAMERA_Y, CAMERA_Z, CAMERA_PITCH = 0.122, 0.030, 0.135, math.radians(5)

MATERIALS = {
    "wood": "0.72 0.53 0.35 1", "tile": "0.80 0.84 0.86 1", "concrete": "0.62 0.61 0.59 1",
    "wall": "0.93 0.91 0.87 1", "fabric": "0.33 0.42 0.52 1", "rug": "0.62 0.25 0.22 1",
    "furniture": "0.45 0.31 0.20 1", "white": "0.95 0.95 0.95 1", "metal": "0.55 0.57 0.60 1",
    "grid": "0.8 0.8 0.8 1", "plant": "0.24 0.45 0.25 1", "dark": "0.13 0.14 0.15 1", "accent": "0.93 0.68 0.16 1",
}


class Builder:
    def __init__(self) -> None:
        self.geoms: list[str] = []

    def box(self, x0, x1, y0, y1, z0, z1, material, name="") -> None:
        label = f'name="{name}" ' if name else ""
        self.geoms.append(
            f'<geom {label}class="world" type="box" material="{material}" '
            f'pos="{(x0 + x1) / 2:.4f} {(y0 + y1) / 2:.4f} {(z0 + z1) / 2:.4f}" '
            f'size="{(x1 - x0) / 2:.4f} {(y1 - y0) / 2:.4f} {(z1 - z0) / 2:.4f}"/>')

    def cylinder(self, x, y, r, z0, z1, material) -> None:
        self.geoms.append(
            f'<geom class="world" type="cylinder" material="{material}" '
            f'pos="{x:.4f} {y:.4f} {(z0 + z1) / 2:.4f}" size="{r:.4f} {(z1 - z0) / 2:.4f}"/>')

    def floor(self, name, x0, x1, y0, y1, material, holes=HOLES) -> None:
        """Dalle percée des trous qui la traversent."""
        hits = [h for h in holes if h[0] < x1 and h[1] > x0 and h[2] < y1 and h[3] > y0]
        pieces = [(x0, x1, y0, y1)]
        for hx0, hx1, hy0, hy1 in hits:
            cut = []
            for a, b, c, d in pieces:
                if hx0 >= b or hx1 <= a or hy0 >= d or hy1 <= c:
                    cut.append((a, b, c, d))
                    continue
                cut += [(a, hx0, c, d), (hx1, b, c, d), (hx0, hx1, c, hy0), (hx0, hx1, hy1, d)]
            pieces = [p for p in cut if p[1] - p[0] > 1e-6 and p[3] - p[2] > 1e-6]
        for i, (a, b, c, d) in enumerate(pieces):
            self.box(a, b, c, d, -0.2, 0, material, f"floor_{name}_{i}")

    def wall(self, axis, at, start, end, doors=()) -> None:
        """Cloison le long de `axis`, à l'abscisse `at`, avec ouvertures (début, fin)."""
        def segment(a, b, z0, z1):
            half = WALL_T / 2
            if axis == "x":
                self.box(a, b, at - half, at + half, z0, z1, "wall")
            else:
                self.box(at - half, at + half, a, b, z0, z1, "wall")
        cursor = start
        for a, b in doors:
            segment(cursor, a, 0, WALL_H)
            segment(a, b, DOOR_H, WALL_H)
            cursor = b
        if end > cursor:
            segment(cursor, end, 0, WALL_H)

    def table(self, x0, x1, y0, y1, height, material="furniture", leg=0.025) -> None:
        self.box(x0, x1, y0, y1, height - 0.03, height, material)
        for x in (x0 + leg, x1 - leg):
            for y in (y0 + leg, y1 - leg):
                self.box(x - leg, x + leg, y - leg, y + leg, 0, height - 0.03, material)

    def chair(self, x, y, back) -> None:
        self.table(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0.45, leg=0.018)
        edge = y + (0.17 if back > 0 else -0.2)
        self.box(x - 0.2, x + 0.2, edge, edge + 0.03, 0.45, 0.85, "furniture")


def apartment() -> list[str]:
    b = Builder()
    for room in ROOMS:
        b.floor(*room)
    # Dessous : étage inférieur, marches, fond de la douche
    b.box(-0.1, SIZE_X + 0.1, -0.1, SIZE_Y + 0.1, -1.5, -1.3, "concrete", "lower_floor")
    for i in range(5):
        x = STAIRS[0] + 0.22 * i
        b.box(x, x + 0.22, STAIRS[2], STAIRS[3], -0.2 * (i + 1) - 0.1, -0.2 * (i + 1), "furniture", f"stair_{i}")
    b.box(*SHOWER, -0.2, -0.06, "white", "shower_floor")

    # Murs extérieurs puis cloisons
    t = 0.1
    b.box(-t, SIZE_X + t, -t, 0, 0, WALL_H, "wall")
    b.box(-t, SIZE_X + t, SIZE_Y, SIZE_Y + t, 0, WALL_H, "wall")
    b.box(-t, 0, 0, SIZE_Y, 0, WALL_H, "wall")
    b.box(SIZE_X, SIZE_X + t, 0, SIZE_Y, 0, WALL_H, "wall")
    b.wall("y", 5.0, 0, 6, doors=[(2.62, 3.58)])
    b.wall("x", 3.7, 5, 10, doors=[(5.6, 6.4), (8.05, 8.75)])
    b.wall("x", 2.5, 5, 10, doors=[(5.6, 6.4), (8.05, 8.75)])
    b.wall("y", 7.9, 0, 2.5)
    b.wall("y", 7.9, 3.7, 6)
    # Barres de seuil de 5 mm
    b.box(8.05, 8.75, 3.68, 3.72, 0, 0.005, "metal", "sill_sdb")
    b.box(8.05, 8.75, 2.48, 2.52, 0, 0.005, "metal", "sill_cellier")

    # Séjour : coin salon au sud-ouest, repas au nord, cuisine à l'ouest
    b.box(0.9, 3.1, 0.7, 2.1, 0, 0.006, "rug", "rug")
    b.box(0.9, 2.9, 0.02, 0.85, 0, 0.42, "fabric", "sofa")
    b.box(0.9, 2.9, 0.02, 0.22, 0.42, 0.85, "fabric")
    b.table(1.4, 2.5, 1.2, 1.7, 0.40)
    b.box(4.55, 4.95, 0.5, 2.0, 0, 0.45, "furniture", "tv_stand")
    b.box(4.80, 4.84, 0.65, 1.85, 0.5, 1.2, "dark")
    b.box(0.0, 0.6, 3.6, 6.0, 0, 0.90, "white", "kitchen")
    b.box(0.6, 1.8, 5.4, 6.0, 0, 0.90, "white")
    b.table(2.6, 4.2, 4.3, 5.2, 0.75, leg=0.03)
    for x in (3.0, 3.8):
        b.chair(x, 4.0, -1)
        b.chair(x, 5.5, 1)
    b.cylinder(4.65, 5.65, 0.17, 0, 0.35, "concrete")
    b.cylinder(4.65, 5.65, 0.26, 0.5, 1.3, "plant")
    b.box(3.35, 3.62, 2.35, 2.45, 0, 0.09, "dark", "shoe")

    # Chambre
    b.box(5.25, 7.1, 4.55, 5.98, 0.12, 0.50, "fabric", "bed")
    for x in (5.3, 7.05):
        for y in (4.6, 5.93):
            b.cylinder(x, y, 0.03, 0, 0.12, "furniture")
    b.box(7.25, 7.85, 4.9, 5.98, 0, 2.0, "furniture", "wardrobe")
    # Salle de bains
    b.box(7.96, 8.45, 5.35, 5.98, 0, 0.85, "white", "washer")
    b.box(9.55, 9.98, 4.1, 4.75, 0, 0.42, "white", "toilet")
    # Bureau
    b.table(5.1, 6.6, 0.05, 0.75, 0.74, leg=0.03)
    b.cylinder(5.85, 1.05, 0.28, 0.03, 0.09, "dark")
    b.cylinder(5.85, 1.05, 0.03, 0.09, 0.42, "metal")
    b.cylinder(5.85, 1.05, 0.24, 0.42, 0.50, "dark")
    b.box(7.5, 7.84, 0.1, 1.5, 0, 1.8, "furniture", "bookshelf")
    b.box(6.9, 7.1, 1.5, 1.7, 0, 0.20, "accent", "toy_box")
    # Cellier
    b.box(7.96, 8.3, 0.05, 1.6, 0, 1.6, "metal", "shelf")
    return b.geoms


# Banc d'essai : (x0, x1, y0, y1)
PIT = (8.0, 9.5, 2.2, 3.8)  # fosse de 1,2 m
STEP_30 = (8.0, 9.5, 0.3, 1.7)  # creux de 30 mm
PLATE_3 = (8.0, 9.3, 4.4, 5.7)  # plaque de 3 mm
PLATE_10 = (6.3, 7.3, 4.6, 5.6)  # plaque de 10 mm
BENCH_WALL_H = 1.2


def bench() -> list[str]:
    """Salle nue de 10 x 6 m, quadrillée tous les 0,5 m."""
    b = Builder()
    b.floor("banc", 0, SIZE_X, 0, SIZE_Y, "grid", holes=(PIT, STEP_30))
    b.box(-0.1, SIZE_X + 0.1, -0.1, SIZE_Y + 0.1, -1.4, -1.2, "concrete", "lower_floor")
    b.box(*STEP_30, -0.2, -0.03, "concrete", "floor_step")
    b.box(*PLATE_3, 0, 0.003, "rug", "plate_3")
    b.box(*PLATE_10, 0, 0.010, "fabric", "plate_10")
    t = 0.1
    for x0, x1, y0, y1 in ((-t, SIZE_X + t, -t, 0), (-t, SIZE_X + t, SIZE_Y, SIZE_Y + t),
                           (-t, 0, 0, SIZE_Y), (SIZE_X, SIZE_X + t, 0, SIZE_Y)):
        b.box(x0, x1, y0, y1, 0, BENCH_WALL_H, "white")
    return b.geoms


def robot() -> str:
    hull = GEO.hull_radius
    wheels, actuators = [], []
    for i, a in enumerate(GEO.wheel_angles):
        c, s = math.cos(a), math.sin(a)
        rollers = []
        for k in range(N_ROLLERS):
            p = 2 * math.pi * k / N_ROLLERS
            u, v = math.cos(p), math.sin(p)
            d = WHEEL_R - ROLLER_B
            rollers.append(f'''
        <body pos="{d * u:.6f} {d * v:.6f} 0" zaxis="{-v:.6f} {u:.6f} 0">
          <joint type="hinge" axis="0 0 1" damping="2e-6" armature="2e-6"/>
          <geom class="roller" size="{ROLLER_B} {ROLLER_B} {ROLLER_A:.5f}"/>
        </body>''')
        wheels.append(f'''
      <body name="wheel_{i}" pos="{GEO.wheel_offset * c:.6f} {GEO.wheel_offset * s:.6f} {WHEEL_R}" zaxis="{c:.6f} {s:.6f} 0">
        <joint name="wheel_{i}" type="hinge" axis="0 0 1" armature="0.0004"/>
        <geom class="visual" type="cylinder" size="{WHEEL_R - 2 * ROLLER_B + 0.002:.4f} 0.008" material="metal" mass="0.02"/>{"".join(rollers)}
      </body>''')
        actuators.append(f'<motor name="motor_{i}" joint="wheel_{i}" gear="1"/>')
    cameras = "".join(
        f'<camera name="{n}" pos="{CAMERA_X} {y} {CAMERA_Z}" fovy="48" '
        f'xyaxes="0 -1 0 {math.sin(CAMERA_PITCH):.5f} 0 {math.cos(CAMERA_PITCH):.5f}"/>'
        f'<geom class="visual" type="cylinder" pos="{CAMERA_X - 0.006} {y} {CAMERA_Z}" size="0.009 0.004" '
        f'zaxis="1 0 0" material="dark"/>'
        for n, y in (("left", CAMERA_Y), ("right", -CAMERA_Y)))
    body = f'''
    <body name="chassis">
      <freejoint name="root"/>
      <geom name="hull" class="robot" type="cylinder" pos="0 0 0.0975" size="{hull} 0.0625" material="accent" mass="0.6"/>
      <geom class="visual" type="cylinder" pos="0 0 0.05" size="{hull - 0.012} 0.006" material="dark" mass="0.5"/>
      <geom class="visual" type="box" pos="0 0.035 0.096" size="0.08 0.032 0.015" material="metal" mass="{BATTERY_MASS_IT}"/>
      <geom class="visual" type="box" pos="0 -0.045 0.095" size="0.065 0.022 0.013" material="metal" mass="{BATTERY_MASS_MOTOR}"/>
      <geom class="visual" type="cylinder" pos="0 0 {RING_Z}" size="{hull + 0.001} 0.008" material="dark"/>
      {cameras}{"".join(wheels)}
    </body>'''
    return body, "\n    ".join(actuators)


WORLDS = {"appartement": apartment, "banc": bench}


def build_mjcf(world: str = "appartement", low_walls: bool = False, width: int = 640, height: int = 480,
               shadows: bool = False) -> str:
    """`low_walls`, `width`, `height`, `shadows` : pour le rendu des vidéos seulement."""
    global WALL_H, DOOR_H
    saved = WALL_H, DOOR_H
    if low_walls:
        WALL_H, DOOR_H = 0.20, 0.199
    try:
        geoms = WORLDS[world]()
    finally:
        WALL_H, DOOR_H = saved
    body, actuators = robot()
    textures = '''
    <texture type="skybox" builtin="gradient" rgb1="0.75 0.82 0.88" rgb2="0.95 0.95 0.93" width="128" height="768"/>
    <texture name="planks" type="2d" builtin="checker" rgb1="0.74 0.55 0.37" rgb2="0.66 0.47 0.30" width="256" height="256"/>
    <texture name="tiles" type="2d" builtin="checker" rgb1="0.82 0.86 0.88" rgb2="0.68 0.74 0.77" width="256" height="256"/>
    <texture name="grid" type="2d" builtin="checker" rgb1="0.80 0.82 0.83" rgb2="0.68 0.71 0.73" width="256" height="256"/>'''
    materials = []
    for name, rgba in MATERIALS.items():
        texture = {"wood": 'texture="planks" texrepeat="4 1" texuniform="true"',
                   "grid": 'texture="grid" texrepeat="1 1" texuniform="true"',
                   "tile": 'texture="tiles" texrepeat="3 3" texuniform="true"'}.get(name)
        materials.append(f'<material name="{name}" {texture or f"""rgba="{rgba}" """} specular="0.1"/>')
    lights = ('<light mode="targetbodycom" target="chassis" pos="3 1 6" dir="0 0 -1" diffuse="0.6 0.6 0.56" castshadow="true"/>'
              if shadows else "".join(f'<light pos="{x} 3 2.4" dir="0 0 -1" diffuse="0.45 0.45 0.42" castshadow="false"/>'
                                      for x in (2.5, 7)))
    return f'''<mujoco model="canard">
  <option timestep="0.001" integrator="implicitfast" cone="elliptic" impratio="5" noslip_iterations="3"/>
  <visual>
    <global offwidth="{width}" offheight="{height}"/>
    <headlight ambient="0.35 0.35 0.35" diffuse="0.35 0.35 0.35" specular="0 0 0"/>
    <map znear="0.002" zfar="20"/>
    <quality shadowsize="{4096 if shadows else 0}"/>
  </visual>
  <default>
    <default class="world"><geom contype="1" conaffinity="2" group="0" friction="0.8 0.005 0.0001"/></default>
    <default class="robot"><geom contype="2" conaffinity="1" group="3" friction="0.4 0.005 0.0001"/></default>
    <default class="visual"><geom contype="0" conaffinity="0" group="3" mass="0"/></default>
    <default class="roller"><geom type="ellipsoid" contype="2" conaffinity="1" group="3" mass="0.002"
      friction="0.8 0.005 0.0001" condim="3" priority="1" solref="0.004 1" material="dark"/></default>
  </default>
  <asset>{textures}
    {"".join(materials)}
  </asset>
  <worldbody>
    {lights}
    {chr(10).join(geoms)}{body}
  </worldbody>
  <actuator>
    {actuators}
  </actuator>
</mujoco>'''
