"""Maquette paramétrique du canard. Cotes en mm, repère robot : x vers l'avant, y à gauche, z en haut.

Toutes les pièces sont placées dans la posture de roulage. `groupe` donne l'articulation qui les
entraîne : base, lacet (M4), cou (M5), tete (M6), bec (M7) ; `PIVOTS` donne les axes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import (Axis, Box, Circle, Compound, Cone, Cylinder, Edge, Face, Location, Part, Plane, Polygon, Polyline,
                       Pos, Rectangle, RectangleRounded, Rot, Solid, Sphere, Wire, extrude, loft, make_face, mirror, scale)

# --- Enveloppe imposée par le logiciel et les capteurs ---
R_MAX = 120.0  # rayon de coque utilisé par l'évitement d'obstacles
R_TETE = 160.0  # tête et queue, au-dessus du poitrail : 40 mm de plus, la distance d'arrêt devant un mur
H_MAX = 350.0  # passe sous un meuble de 370 mm
RING_R, RING_Z, RING_TILT = 119.0, 105.0, 5.5  # 8 TMF8820
CLIFF_R, CLIFF_Z, CLIFF_TILT = 112.0, 60.0, 52.0  # 6 VL53L4CD, angle depuis la verticale
WHEEL_R, WHEEL_OFFSET = 40.0, 90.0
WHEEL_ANGLES, CLIFF_ANGLES = (60, 180, 300), tuple(30 + 60 * i for i in range(6))

# --- Étages ---
R_PLATE = 116.5
P1, P2, P3 = 54.0, 93.0, 127.0  # dessous des plateaux de 4 mm ; entretoises de 35 puis 30 mm
T_PLATE, T_THIN = 4.0, 3.0
POST_R, POST_ANGLES = 98.0, tuple(a + d for a in (0, 120, 240) for d in (-22, 22))
Z_BODY = P3 + T_PLATE  # 131, dessous de la mousse
SLAB = 20.0  # épaisseur des plaques de mousse

# --- Cou ---
X0 = 59.0  # axe de lacet, à l'avant du corps
Z_BRIDGE = Z_BODY + 25  # 156, entretoises de 25 mm
Z_TURRET = Z_BRIDGE + T_THIN  # 159
J2 = (X0, Z_TURRET + T_THIN + 28)  # (x, z) de l'axe de tangage bas
NECK, LEAN = 66.0, -10.0  # entraxe des deux tangages ; inclinaison au repos (négatif = vers l'arrière)
J3 = (J2[0] + NECK * math.sin(math.radians(LEAN)), J2[1] + NECK * math.cos(math.radians(LEAN)))
Z_SKULL = J3[1] + 28  # dessous de la platine de tête
XT = J3[0] + 2.07  # origine en x des cotes de la tête et du bec
J4 = (XT + 41.0, Z_SKULL - 13.5)  # axe du bec
PIVOTS = {"lacet": ((X0, 0, 0), (0, 0, 1)), "cou": ((J2[0], 0, J2[1]), (0, 1, 0)),
          "tete": ((J3[0], 0, J3[1]), (0, 1, 0)), "bec": ((J4[0], 0, J4[1]), (0, 1, 0))}
PARENTS = {"base": None, "lacet": "base", "cou": "lacet", "tete": "cou", "bec": "tete"}
COURSES = {"lacet": (-60, 60), "cou": (-10, 20), "tete": (-25, 20), "bec": (0, 30)}  # degrés depuis le repos
SALUT = 20  # degrés : au-delà de cette somme cou + tête, le bec reste fermé (il toucherait le poitrail)

DENSITE = {"contreplaque": 0.68e-3, "pmma": 1.19e-3, "pla": 0.8e-3, "xps": 0.033e-3, "eva": 0.10e-3}  # g/mm³
# PLA : 1,24 g/cm³ rempli à 65 % environ (parois et 30 % de remplissage).


@dataclass
class Piece:
    ref: str
    nom: str
    groupe: str
    procede: str  # laser, impression, mousse, eva, achat
    matiere: str
    forme: Part | Compound | Solid
    masse: float | None = None  # g ; sinon, volume x densité
    dessin: Face | None = None  # contour à découper
    epaisseur: float = 0.0
    couleur: str = "noir"
    instance: int = 1

    @property
    def grammes(self) -> float:
        return self.masse if self.masse is not None else self.forme.volume * DENSITE[self.matiere]


def vec(angle: float, r: float, z: float = 0.0) -> tuple[float, float, float]:
    a = math.radians(angle)
    return r * math.cos(a), r * math.sin(a), z


def poly(points) -> Face:
    return make_face(Polyline(*[(*p,) for p in points], close=True)).face()


def trou(x, y, d) -> object:
    return Pos(x, y) * Circle(d / 2)


def xz(points, y0, y1) -> Part:
    """Prisme de profil (x, z) entre y0 et y1."""
    plan = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))  # y local = z du robot
    return extrude(plan * poly(points), -(y1 - y0))


# --- XL330 : boîtier 20 x 34 x 23, axe à 9,5 du bout, palonnier et contre-palonnier de 3 mm ---

VIS_BOITIER = [(sx * 8, y) for sx in (-1, 1) for y in (-7.5, 22.5)]
VIS_PALONNIER = [(6, 0), (0, 6), (-6, 0), (0, -6)]


def moteur() -> Part:
    """Repère local : z = axe (palonnier vers +z), y = grande longueur, centre au milieu du boîtier."""
    corps = Pos(0, 7.5, 0) * Box(20, 34, 23)
    return corps + Pos(0, 0, 13) * Cylinder(8, 3) + Pos(0, 0, -13) * Cylinder(8, 3)


def plan_moteur(nom: str) -> Location:
    if nom == "M4":
        return Location(Plane((X0, 0, Z_BRIDGE - 11.5), x_dir=(0, 1, 0), z_dir=(0, 0, 1)))
    if nom == "M5":  # grande longueur vers le bas
        return Location(Plane((J2[0], 0, J2[1]), x_dir=(1, 0, 0), z_dir=(0, 1, 0)))
    if nom == "M6":  # vers le haut
        return Location(Plane((J3[0], 0, J3[1]), x_dir=(-1, 0, 0), z_dir=(0, 1, 0)))
    if nom == "M7":  # vers l'arrière
        return Location(Plane((J4[0], 0, J4[1]), x_dir=(0, 0, -1), z_dir=(0, 1, 0)))
    a = WHEEL_ANGLES[int(nom[1]) - 1]
    return Location(Plane(vec(a, 65.5, WHEEL_R), x_dir=(0, 0, 1), z_dir=vec(a, 1)))


# --- Pièces imprimées ---

def berceau() -> Part:
    """I1 : tient un XL330 par le bout opposé à l'axe (M5 et M6). Repère du moteur."""
    p = Pos(0, 26.5, 0) * Box(36, 3, 28.6)
    for s in (-1, 1):
        p += Pos(0, 21, s * 12.95) * Box(20, 14, 2.7)
        for sx in (-1, 1):
            p -= Pos(sx * 8, 22.5, s * 13) * Cylinder(1.15, 6)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p -= Pos(sx * 14.5, 26.5, sz * 9) * Rot(90, 0, 0) * Cylinder(1.6, 10)
    return p


def etrier_bec() -> Part:
    """I2 : suspend M7 sous la platine de tête. Repère du moteur (x local vers le bas)."""
    p = Pos(-12, 8, 0) * Box(3, 33, 28.6)
    for s in (-1, 1):
        joue = Pos(-8.75, 8, s * 12.95) * Box(9.5, 33, 2.7) - Cylinder(8.7, 40)
        for y in (-7.5, 22.5):
            joue -= Pos(-8, y, s * 13) * Cylinder(1.15, 6)
        p += joue
    for y in (4, 17):
        p -= Pos(-12, y, 0) * Rot(0, 90, 0) * Cylinder(1.6, 10)
        p -= Pos(-10.5, y, 0) * Rot(0, -90, 0) * Cone(1.6, 3.2, 1.7)
    return p


def equerre_roue() -> Part:
    """I3 : fixe un moteur de roue sous le plateau P1. Repère du moteur (x local vers le haut)."""
    p = Pos(0, 7.5, 12.9) * Box(20, 34, 2.8) + Pos(12, 7.5, 1.4) * Box(4, 34, 25.8)
    p -= Pos(0, 0, 13) * Cylinder(8.7, 10)
    for x, y in VIS_BOITIER:
        p -= Pos(x, y, 13) * Cylinder(1.15, 6)
    for y in (-3, 18):
        p -= Pos(12, y, -4) * Rot(0, 90, 0) * Cylinder(1.6, 10)
    return p


def support_couronne() -> Part:
    """I4 : porte un TMF8820 (carte de 25,4 x 12,7) incliné de 5,5°. Repère : x radial, origine au point optique."""
    p = Rot(0, -RING_TILT, 0) * (Pos(-4.5, 0, 0) * Box(2.4, 28, 14))
    p += Pos(-11, 0, -6.6) * Box(14, 20, 2.8)
    for s in (-1, 1):
        p -= Pos(-12.5, s * 6, -7) * Cylinder(1.6, 10)
        p -= Rot(0, -RING_TILT, 0) * (Pos(-4.5, s * 10.16, 0) * Rot(0, 90, 0) * Cylinder(1.4, 10))
    p -= Rot(0, -RING_TILT, 0) * (Pos(-4.5, 0, 0) * Box(10, 12, 6))
    return p & (Pos(-10, 0, -1) * Box(40, 40, 14))


def support_sol() -> Part:
    """I5 : porte un VL53L4CD (carte de 13 x 18) incliné de 52°. Repère : x radial, origine au point optique."""
    plaque = Pos(-2.17, 0, 1.69) * Rot(0, 180 - CLIFF_TILT, 0) * Box(15, 18, 2.4)
    p = plaque + Pos(-20, 0, -0.6) * Box(28, 10, 2.8) + Pos(-9, 0, -0.6) * Box(6, 18, 2.8) + Pos(-7.5, 0, 3) * Box(3, 18, 8)
    p -= Pos(-2.17, 0, 1.69) * Rot(0, 180 - CLIFF_TILT, 0) * Box(6, 8, 10)
    for x in (-28, -15):
        p -= Pos(x, 0, 0) * Cylinder(1.6, 6)
    return p


def section_yz(x, demi, z0, z1, chanfrein) -> Face:
    c = chanfrein
    pts = [(demi, z0 + c), (demi, z1 - c), (demi - 2 * c, z1), (-demi + 2 * c, z1), (-demi, z1 - c), (-demi, z0 + c),
           (-demi + 2 * c, z0), (demi - 2 * c, z0)]
    return Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * poly(pts)


def troncons(sections) -> Part:
    p = None
    for a, b in zip(sections, sections[1:]):
        t = loft([a, b], ruled=True)
        p = t if p is None else p + t
    return p


def bec_haut() -> Part:
    """I6 : demi-bec fixe, creux, vissé sur la languette de la platine de tête."""
    z = Z_SKULL
    dehors = troncons([section_yz(XT + x, d, z + a, z + b, c) for x, d, a, b, c in
                       ((55.5, 25, -8, 17, 4), (68, 22, -7, 9.5, 3), (88, 29, -6, 4.5, 1.5), (102, 30, -5, 3.5, 1.2), (109, 21, -4, 3.5, 1))])
    dedans = troncons([section_yz(XT + x, d, z + a, z + b, c) for x, d, a, b, c in
                       ((55, 23, -9, 15, 3.5), (68, 20, -9, 7, 2.5), (88, 26.5, -9, 2, 1), (101, 27, -9, 1, .8))])
    p = dehors - dedans
    # Semelle sous le bec, où se visse la languette (z + 3 au dessus)
    p += Pos(XT + 64, 0, z + 4.2) * Box(14, 40, 2.4) & dehors
    for s in (-1, 1):
        p -= Pos(XT + 64, s * 9, z + 4) * Cylinder(1.6, 60)
        p -= Pos(XT + 77, s * 8, z + 4) * Cylinder(1.8, 60)  # narines
    return p


def bec_bas() -> Part:
    """I7 : mandibule mobile ; sa fourche se visse sur le palonnier et le contre-palonnier de M7."""
    z = Z_SKULL
    p = troncons([section_yz(XT + x, d, z + a, z + b, c) for x, d, a, b, c in
                  ((56, 19.5, -20, -9.5, 2), (74, 18.5, -16, -8.5, 1.5), (90, 26, -12, -7.5, 1), (103, 24, -9.5, -6.2, 0.6))])
    p -= troncons([section_yz(XT + x, d, z + a, z + b, c) for x, d, a, b, c in
                   ((62, 15, -17, 0, 1), (74, 14.5, -13.5, 0, 1), (90, 22.5, -10, 0, 0.6))])
    for s in (-1, 1):
        bras = xz([(J4[0], J4[1] - 9), (J4[0] + 17, z - 20), (J4[0] + 17, z - 10), (J4[0], J4[1] + 9)], 14.6, 17.6)
        bras += Pos(J4[0], 16.1, J4[1]) * Rot(90, 0, 0) * Cylinder(9, 3)
        for a, b in VIS_PALONNIER:
            bras -= Pos(J4[0] + a, 16, J4[1] + b) * Rot(90, 0, 0) * Cylinder(1.15, 10)
        bras -= Pos(J4[0], 16, J4[1]) * Rot(90, 0, 0) * Cylinder(3, 10)
        p += bras if s > 0 else mirror(bras, Plane.XZ)
    return p


def monocle() -> Part:
    """I8 : bague de l'œil droit, collée sur la joue."""
    return Cylinder(17, 9) - Pos(0, 0, 2) * Cylinder(13.5, 9) - Cylinder(5, 30)


def moyeu() -> Part:
    """I9 : liaison palonnier - roue. À adapter à l'alésage de la roue achetée."""
    p = Cylinder(10, 3) + Pos(0, 0, 8.5) * Cylinder(6, 14)
    for a, b in VIS_PALONNIER:
        p -= Pos(a, b, 0) * Cylinder(1.15, 10)
        p -= Pos(a, b, 8.5) * Cylinder(2.1, 14.1)
    return p - Pos(0, 0, 8) * Cylinder(1.6, 40)


# --- Découpe laser ---

def couronne_trous(points, d):
    s = None
    for x, y in points:
        c = trou(x, y, d)
        s = c if s is None else s + c
    return s


POSTES = [vec(a, POST_R)[:2] for a in POST_ANGLES]
PONT = [(X0 - 7 + sx * 26, sy * 18) for sx in (-1, 1) for sy in (-1, 1)]
BERCEAU_VIS = [(sx * 14.5, sy * 9) for sx in (-1, 1) for sy in (-1, 1)]


def plateau_bas():
    """L1 : roues dessous, batterie 3S dessus."""
    s = Circle(R_PLATE)
    for a in WHEEL_ANGLES:
        s -= Rot(0, 0, a) * Pos(78 + 30, 0) * Rectangle(60, 82)
        for t in (-1, 1):  # passage du faisceau des capteurs de sol
            s -= Rot(0, 0, a + 30 * t) * Pos(CLIFF_R + 4, 0) * Rectangle(23, 22)
            s -= Rot(0, 0, a) * Pos(92 + 20, t * 48) * Rectangle(40, 18)
        for y in (-3, 18):  # équerres : (radial, tangentiel) dans le repère de la roue
            s -= Rot(0, 0, a) * trou(65.5 - 4, -y, 3.2)
    for a in CLIFF_ANGLES:
        for r in (84, 97):
            s -= Rot(0, 0, a) * trou(r, 0, 3.2)
    s -= couronne_trous(POSTES, 3.2)
    for y in (-22, 22):  # sangles de la batterie
        for x in (-45, 45):
            s -= Pos(x, y * 1.68) * Rectangle(22, 3)
    return s - Pos(0, 0) * Circle(9)


def plateau_milieu():
    """L2 : couronne de télémètres, batterie 2S, Raspberry Pi, carte capteurs."""
    s = Circle(R_PLATE) - couronne_trous(POSTES, 3.2)
    for i in range(8):
        for t in (-1, 1):
            s -= Rot(0, 0, 45 * i) * trou(RING_R - 12.5, 6 * t, 3.2)
    s -= couronne_trous([(-38.75 + dx, 33 + dy) for dx in (0, 58) for dy in (-24.5, 24.5)], 2.7)  # Raspberry Pi 4
    for x in (-45, 45):
        for y in (-70, -20):
            s -= Pos(x, y) * Rectangle(22, 3)
    for x in (-82, 0, 82):
        s -= Pos(x, 0) * RectangleRounded(12, 20, 4) if x else Pos(-2, -8) * RectangleRounded(30, 12, 4)
    return s


def plateau_haut():
    """L3 : porte la mousse, le pont du cou et les caméras."""
    s = Circle(R_PLATE) - couronne_trous(POSTES, 3.2) - couronne_trous(PONT, 3.2)
    s -= Pos(X0 - 7, 0) * RectangleRounded(36, 24, 4)  # câbles et moteur M4
    for y in (-30, 30):  # câbles des caméras
        s -= Pos(86, y) * RectangleRounded(12, 16, 3)
    for a in (75, 105, 255, 285, 180):  # aération
        s -= Rot(0, 0, a) * Pos(80, 0) * RectangleRounded(26, 10, 4)
    return s


def pont():
    """L4 : porte M4, palonnier vers le haut."""
    s = Pos(X0 - 7, 0) * RectangleRounded(62, 46, 5) - couronne_trous(PONT, 3.2) - Pos(X0, 0) * Circle(8.7)
    return s - couronne_trous([(X0 - y, x) for x, y in VIS_BOITIER], 2.2)


def tourelle():
    """L5 : tourne avec M4 et porte M5."""
    s = Pos(X0, 0) * Circle(28) - Pos(X0, 0) * Circle(3) - couronne_trous([(X0 + x, y) for x, y in VIS_PALONNIER], 2.2)
    s -= couronne_trous([(X0 + x, y) for x, y in BERCEAU_VIS], 3.2)
    return s - Pos(X0 - 22, 0) * RectangleRounded(6, 14, 2.5)


def flasque_cou():
    """L6 : os du cou, de J2 (origine) à J3 (0, NECK)."""
    s = Circle(11) + Pos(0, NECK) * Circle(11) + Pos(0, NECK / 2) * Rectangle(17, NECK)
    for y in (0, NECK):
        s -= trou(0, y, 6) + couronne_trous([(a, y + b) for a, b in VIS_PALONNIER], 2.2)
    s -= trou(0, NECK / 2, 3.2)
    for k in (-1, 1):  # allègement
        s -= Pos(0, NECK / 2 + k * 10.5) * RectangleRounded(9, 7, 2)
    return s


def anneau_cou(k=0):
    """L7 : vertèbre lumineuse, enfilée sur les deux flasques."""
    s = Polygon(*[((27 - 3 * k) * math.cos(math.radians(a + 22.5)), 27 * math.sin(math.radians(a + 22.5))) for a in range(0, 360, 45)], align=None)
    return s - Rectangle(17.4, 35.4)


def platine_tete():
    """L8 : platine de tête ; sa languette porte le demi-bec du haut."""
    s = poly([(XT + x, y) for x, y in ((-24, -18), (46, -18), (46, -15), (71, -15), (71, 15), (46, 15), (46, 18), (-24, 18))])
    s = s - couronne_trous([(J3[0] + x, y) for x, y in BERCEAU_VIS], 3.2)
    s -= couronne_trous([(J4[0] - y, 0) for y in (4, 17)], 3.2) + couronne_trous([(XT + 64, 9), (XT + 64, -9)], 3.2)
    return s - Pos(XT - 20, 0) * Rectangle(5, 12)


def collerette():
    """L9 : anneau lumineux autour de la sortie du cou."""
    return Pos(X0 - 3, 0) * (Circle(42) - Circle(35))


def houppe(k):
    """L10, L11 : lames de la houppe, couchées vers l'arrière (x, z relatifs au sommet du crâne)."""
    if k == 0:
        return poly([(4, -16), (2, 0), (-14, 9), (-38, 14), (-66, 11), (-50, 3), (-73, -5), (-52, -9), (-70, -21), (-46, -21), (-30, -28)])
    return poly([(-4, -16), (-8, -1), (-28, 6), (-52, 4), (-39, -4), (-57, -11), (-40, -15), (-28, -24)])


def lame_queue(k):
    """L12 : boucle de queue du canard mâle ; L13 : rectrices (x, z du robot)."""
    if k == 0:
        return poly([(-108, 202), (-128, 210), (-142, 226), (-148, 245), (-143, 262), (-129, 271), (-114, 267), (-108, 254), (-114, 246),
                     (-119, 257), (-129, 259), (-136, 252), (-136, 242), (-129, 229), (-112, 219)])
    return poly([(-108, 196), (-134, 206), (-158, 224), (-147, 225), (-155, 240), (-141, 235), (-144, 249), (-128, 236), (-112, 220)])


# --- Mousse ---

# Demi-contours (x, y), de l'avant vers l'arrière : poitrail rond, dos long, croupe qui file vers la queue.
NIVEAUX = {131: [(117, 24), (88, 80), (42, 111), (-45, 110), (-90, 78), (-116, 27)],
           151: [(117, 22), (92, 76), (46, 109), (-48, 108), (-94, 72), (-117, 20)],
           171: [(115, 22), (92, 62), (46, 98), (-50, 96), (-100, 56), (-118, 16)],
           191: [(107, 20), (87, 46), (44, 78), (-46, 74), (-98, 42), (-130, 14)],
           211: [(99, 16), (85, 34), (46, 46), (10, 38), (-18, 22), (-30, 8)]}


def contour_corps(z):
    z0 = min(131 + 20 * int((z - 131) // 20), 191)
    t = (z - z0) / 20
    demi = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for a, b in zip(NIVEAUX[z0], NIVEAUX[z0 + 20])]
    return demi + [(x, -y) for x, y in reversed(demi)]


def decaler(pts, d):
    """Polygone convexe agrandi de d vers l'extérieur (points dans le sens trigonométrique)."""
    droites = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        l = math.dist((x1, y1), (x2, y2))
        nx, ny = (y2 - y1) / l, (x1 - x2) / l
        droites.append((nx, ny, nx * x1 + ny * y1 + d))
    out = []
    for (a, b, c), (e, f, g) in zip(droites[-1:] + droites[:-1], droites):
        det = a * f - b * e
        out.append(((c * f - b * g) / det, (a * g - c * e) / det))
    return out


def flanc(x, z, d=0.0):
    """y de la surface du flanc gauche, décalée de d."""
    c = decaler(contour_corps(z), d)[:6]
    for (x1, y1), (x2, y2) in zip(c, c[1:]):
        if x2 <= x <= x1:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    raise ValueError((x, z))


def tube(points, d) -> Compound:
    """Cordon lumineux de diamètre d suivant une ligne brisée."""
    parts = []
    for a, b in zip(points, points[1:]):
        l = math.dist(a, b)
        u = [(q - p) / l for p, q in zip(a, b)]
        parts.append(Location(Plane([(p + q) / 2 for p, q in zip(a, b)], z_dir=u)) * Cylinder(d / 2, l))
    return Compound(children=parts)


def subdiviser(pts, pas):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(a, b) / pas))
        out += [tuple(p + (q - p) * k / n for p, q in zip(a, b)) for k in range(1, n + 1)]
    return out


# Aile repliée, vue de côté (x, z) ; elle épouse le flanc. Traits : plumes.
AILE = [(40, 177), (32, 165), (6, 160), (-30, 161), (-62, 169), (-88, 178), (-112, 190), (-60, 189), (0, 190), (28, 187)]
TRAITS_AILE = ([(22, 178), (-10, 173), (-52, 176), (-80, 183)], [(12, 169), (-14, 166.5), (-46, 169)])
EP_AILE, D_NEON = 3.8, 4.0  # 3,8 mm à l'horizontale = 3 mm d'EVA sur un flanc incliné


def aile() -> Part:
    """E4 : aile gauche en EVA, collée sur le flanc."""
    coque = None
    for z0 in (151, 171):
        haut, bas = (decaler(contour_corps(z), EP_AILE) for z in (z0 + 20, z0))
        t = loft([Pos(0, 0, z0) * poly(bas), Pos(0, 0, z0 + 20) * poly(haut)], ruled=True)
        t -= loft([Pos(0, 0, z0) * poly(contour_corps(z0)), Pos(0, 0, z0 + 20) * poly(contour_corps(z0 + 20))], ruled=True)
        t &= xz(AILE, 5, 130)
        coque = t if coque is None else coque + t
    return coque


def neon_aile(pts) -> Compound:
    return tube([(x, flanc(x, z, EP_AILE + D_NEON / 2 / math.cos(math.radians(45)) + .3), z) for x, z in subdiviser(pts, 9)], D_NEON)


def deplie(x, z):
    """Position à plat d'un point du flanc (gabarit de l'aile)."""
    u = math.copysign(sum(math.dist((a, flanc(a, z)), (b, flanc(b, z))) for a, b in
                          [(x * k / 20, x * (k + 1) / 20) for k in range(20)]), x) if abs(x) > .01 else 0.0
    v = sum(math.dist((0, flanc(0, a), a), (0, flanc(0, a + (z - 151) / 20), a + (z - 151) / 20)) for a in [151 + (z - 151) * k / 20 for k in range(20)])
    return u, v


# Palme : patte orange incrustée dans la jupe (u le long de la jupe, z)
PALME = [(-5, 88), (5, 88), (6, 68), (24, 42), (13, 45), (0, 38), (-13, 45), (-24, 42), (-6, 68)]
ANGLES_PALMES = (52, -52)


def prisme_palme(a, jeu=0.0) -> Part:
    plan = Plane(origin=(R_PLATE - 25, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return Rot(0, 0, a) * extrude(plan * poly(PALME), 40)


LIGNE = 154.5  # cordon juste au-dessus du joint noir / jaune, hors du champ des caméras


def ligne_flottaison() -> Compound:
    pts = [(x, y, LIGNE) for x, y in decaler(contour_corps(LIGNE), -1.4)]
    return tube(pts + pts[:1], D_NEON)


ARCS_SOL = (0, 120, 240)


def neon_sol(a) -> Part:
    """Ruban collé sous L1, tourné vers le sol."""
    s = Pos(0, 0, P1 - 1.5) * (Cylinder(64, 3) - Cylinder(56, 5))
    return s & Rot(0, 0, a) * Pos(60, 0, P1) * Box(40, 62, 20)


def evidement(z0):
    """Vide central de la tranche commençant à z0."""
    return Pos(X0 - 5, 0) * Circle(44) if z0 < 171 else Pos(X0, 0) * Circle(33)


def tranches_corps() -> list[Part]:
    out = []
    for z0, z1 in zip(NIVEAUX, list(NIVEAUX)[1:]):
        t = loft([Pos(0, 0, z0) * poly(contour_corps(z0)), Pos(0, 0, z1) * poly(contour_corps(z1))], ruled=True)
        if z0 < LIGNE < z1:  # gorge du cordon
            for c in ligne_flottaison().children:
                t -= c
        t -= Pos(0, 0, z0) * extrude(evidement(z0), SLAB)
        for y in (-30, 30):  # logements des caméras
            t -= Pos(88, y, 145) * Box(26, 27, 28)
            if z0 < 171:
                t -= Pos(110, y, 145) * Rot(0, 90, 0) * Cylinder(7.5, 40)
        out.append(t)
    return out


QUEUE = ((-68, 42, 178, 202), (-108, 34, 180, 212), (-138, 20, 197, 226), (-157, 8, 215, 234))  # x, demi-largeur, z bas, z haut


def queue(corps) -> Part:
    p = troncons([section_yz(x, d, a, b, 3) for x, d, a, b in QUEUE])
    for t in corps:
        p -= t
    p = max(p.solids(), key=lambda s: s.volume)
    for k, y in ((0, 0), (1, 13), (1, -13)):
        p -= lame(lame_queue(k), y)
    return p


def lame(face, y, dx=0.0, dz=0.0) -> Part:
    """Plaque de 3 mm dans le plan (x, z), centrée en y."""
    plan = Plane(origin=(dx, y + T_THIN / 2, dz), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return extrude(plan * face, T_THIN)


# Profil de la tête (x, z) relatif à J3, dans le plan de symétrie ; demi-épaisseurs 20 puis 40 mm.
CRANE = [(56, 12), (56, 37), (43, 54), (25, 68), (5, 74), (-16, 71), (-33, 57), (-40, 36), (-34, 14), (-22, 0), (8, -7), (38, -6)]
CENTRE_TETE = (10, 35)
ECHELLES = {0: 1.0, 20: 0.96, 40: 0.64}


def contour_tete(y):
    k = ECHELLES[y]
    return [(J3[0] + CENTRE_TETE[0] + (x - CENTRE_TETE[0]) * k, J3[1] + CENTRE_TETE[1] + (z - CENTRE_TETE[1]) * k) for x, z in CRANE]


def evidement_tete():
    """Vide traversant des deux tranches du milieu : cou, moteurs, départ du bec."""
    x, z = J3
    return [(x - 30, z - 12), (x - 27, z + 12), (x - 27, z + 34), (x + 62, z + 34), (x + 62, z + 1), (x + 27, z + 1), (x + 27, z - 12)]


def tranches_tete(cote: int) -> list[Part]:
    def face(y):
        plan = Plane(origin=(0, cote * y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
        return plan * poly(contour_tete(y))
    dedans = loft([face(0), face(20)], ruled=True) - xz(evidement_tete(), min(0, 20 * cote) - .01, max(0, 20 * cote) + .01)
    for k, y in ((0, 0), (1, 9 * cote)):
        dedans -= lame(houppe(k), y, *SOMMET)
    dehors = loft([face(20), face(40)], ruled=True)
    return [dedans, dehors]


SOMMET = (J3[0] + 2, J3[1] + 74)
OEIL = (J3[0] + 13, J3[1] + 37)


# --- Bandes d'EVA ---

def bande(z0, z1, ouvertures) -> Part:
    """Bande de 3 mm enroulée sur les plateaux ; ouvertures = (angle, demi-largeur, z bas, z haut)."""
    p = Pos(0, 0, (z0 + z1) / 2) * (Cylinder(R_PLATE + 3, z1 - z0) - Cylinder(R_PLATE, z1 - z0 + 1))
    for a, w, a0, a1 in ouvertures:
        p -= Rot(0, 0, a) * Pos(R_PLATE, 0, (a0 + a1) / 2) * Box(30, 2 * w, a1 - a0)
    return p


JUPE = (36, 92, [(a, 13, 30, 66) for a in CLIFF_ANGLES] + [(0, 35, 58, 90)])
CEINTURE = (98, 131, [(45 * i, 14, 97, 112) for i in range(8)])


# --- Composants achetés ---

def roue() -> Part:
    p = Cylinder(25, 14) - Cylinder(6.2, 40)
    galet = Rot(90, 0, 0) * Cylinder(7.6, 13) + Rot(90, 0, 0) * Cylinder(6.4, 18)
    parts = [p] + [Rot(0, 0, 30 * i) * Pos(WHEEL_R - 8, 0, 0) * galet for i in range(12)]
    return Compound(children=parts)


def assemblage() -> list[Piece]:
    P: list[Piece] = []

    def laser(ref, nom, groupe, face, z, matiere="contreplaque", ep=T_PLATE, couleur="noir", forme=None, n=1):
        forme = forme if forme is not None else Pos(0, 0, z) * extrude(face, ep)
        P.append(Piece(ref, nom, groupe, "laser", matiere, forme, dessin=face, epaisseur=ep, couleur=couleur, instance=n))

    def imprime(ref, nom, groupe, forme, couleur="graphite", n=1):
        P.append(Piece(ref, nom, groupe, "impression", "pla", forme, couleur=couleur, instance=n))

    def achat(ref, nom, groupe, forme, masse, couleur="graphite", n=1):
        P.append(Piece(ref, nom, groupe, "achat", "-", forme, masse=masse, couleur=couleur, instance=n))

    # Base roulante
    laser("L1", "Plateau bas", "base", plateau_bas(), P1)
    laser("L2", "Plateau milieu", "base", plateau_milieu(), P2)
    laser("L3", "Plateau haut", "base", plateau_haut(), P3)
    for i, a in enumerate(WHEEL_ANGLES, 1):
        achat("A1", "XL330-M288-T (roue)", "base", plan_moteur(f"M{i}") * moteur(), 18, n=i)
        imprime("I3", "Équerre de moteur de roue", "base", plan_moteur(f"M{i}") * equerre_roue(), n=i)
        axe = Location(Plane(vec(a, WHEEL_OFFSET, WHEEL_R), x_dir=(0, 0, 1), z_dir=vec(a, 1)))
        achat("A2", "Roue omnidirectionnelle Ø 80", "base", axe * roue(), 60, "graphite", n=i)
        imprime("I9", "Moyeu de roue", "base", Location(Plane(vec(a, 81.5, WHEEL_R), x_dir=(0, 0, 1), z_dir=vec(a, 1))) * moyeu(), n=i)
    for i, (x, y) in enumerate(POSTES, 1):
        achat("A3", "Entretoise M3 x 35", "base", Pos(x, y, (P1 + 4 + P2) / 2) * Cylinder(3, P2 - P1 - 4), 2.2, "acier", n=i)
        achat("A4", "Entretoise M3 x 30", "base", Pos(x, y, (P2 + 4 + P3) / 2) * Cylinder(3, P3 - P2 - 4), 1.9, "acier", n=i)
    achat("A5", "Batterie LiPo 3S 8 000 mAh (160 x 64 x 30)", "base", Pos(8, 0, P1 + 4 + 15) * Box(160, 64, 30), 520, "bleu")
    achat("A6", "Batterie LiPo 2S 5 000 mAh (130 x 44 x 26)", "base", Pos(0, -45, P2 + 4 + 13) * Box(130, 44, 26), 250, "bleu")
    achat("A7", "Raspberry Pi 4", "base", Pos(0, 33, P2 + 8) * (Box(85, 56, 1.6) + Pos(32, 0, 9) * Box(21, 50, 16)), 46, "vert")
    achat("A8", "Carte capteurs RP2040", "base", Pos(-84, 0, P2 + 10) * Box(26, 44, 8), 15, "vert")
    achat("A9", "Régulateurs 5 V et interrupteur", "base", Pos(84, 0, P2 + 11) * Box(24, 44, 12), 40, "vert")
    for i in range(8):
        lieu = Rot(0, 0, 45 * i) * Pos(RING_R, 0, RING_Z)
        imprime("I4", "Support de TMF8820", "base", lieu * support_couronne(), n=i + 1)
        achat("A10", "TMF8820 (carte 25,4 x 12,7)", "base", lieu * Rot(0, -RING_TILT, 0) * (Pos(-2.2, 0, 0) * Box(1.6, 25.4, 12.7) + Pos(-.8, 0, 0) * Box(1.4, 5, 2.4)), 2, "noir", n=i + 1)
    for i, a in enumerate(CLIFF_ANGLES, 1):
        lieu = Rot(0, 0, a) * Pos(CLIFF_R, 0, CLIFF_Z)
        imprime("I5", "Support de VL53L4CD", "base", lieu * support_sol(), n=i)
        achat("A11", "VL53L4CD (carte 13 x 18)", "base", lieu * Pos(-.72, 0, .56) * Rot(0, 180 - CLIFF_TILT, 0) * Box(13, 17.8, 1.2), 1, "noir", n=i)
    for y in (30, -30):
        achat("A12", "Caméra USB (carte 25 x 25)", "base", Pos(96, y, 145) * Rot(0, 90, 0) * (Box(25, 25, 6) + Pos(0, 0, 8.5) * Cylinder(7, 13)), 12, "noir", n=1 if y > 0 else 2)

    # Cou
    laser("L4", "Pont du cou", "base", pont(), Z_BRIDGE, ep=T_THIN)
    for i, (x, y) in enumerate(PONT, 1):
        achat("A13", "Entretoise M3 x 25", "base", Pos(x, y, Z_BODY + 12.5) * Cylinder(3, 25), 1.6, "acier", n=i)
    for i, (m, g) in enumerate((("M4", "base"), ("M5", "lacet"), ("M6", "tete"), ("M7", "tete")), 4):
        achat("A1", "XL330-M288-T", g, plan_moteur(m) * moteur(), 18, n=i)
    laser("L5", "Tourelle", "lacet", tourelle(), Z_TURRET, ep=T_THIN)
    imprime("I1", "Berceau de moteur", "lacet", plan_moteur("M5") * berceau(), n=1)
    cou = Location(Plane((J2[0], 0, J2[1]), x_dir=(math.cos(math.radians(LEAN)), 0, -math.sin(math.radians(LEAN))), z_dir=(0, -1, 0)))
    for i, y in enumerate((14.5, -17.5), 1):
        laser("L6", "Flasque du cou", "cou", flasque_cou(), 0, ep=T_THIN, n=i, forme=Pos(0, y, 0) * (cou * extrude(flasque_cou(), -T_THIN)))
    imprime("I10", "Entretoise du cou", "cou", cou * Pos(0, NECK / 2, 0) * (Cylinder(4.5, 29) - Cylinder(1.6, 40)))
    for i, d in enumerate((22, 33, 44), 1):
        axe = cou * Pos(0, d - T_THIN / 2, 0) * Rot(-90, 0, 0)
        laser("L7", "Vertèbre lumineuse", "cou", anneau_cou(), 0, "pmma", T_THIN, "cyan", axe * extrude(anneau_cou(), T_THIN), n=i)
    laser("L9", "Collerette lumineuse", "base", collerette(), 211, "pmma", T_THIN, "magenta")

    # Tête et bec
    imprime("I1", "Berceau de moteur", "tete", plan_moteur("M6") * berceau(), n=2)
    laser("L8", "Platine de tête", "tete", platine_tete(), Z_SKULL, ep=T_THIN)
    imprime("I2", "Étrier du bec", "tete", plan_moteur("M7") * etrier_bec())
    imprime("I6", "Demi-bec supérieur", "tete", bec_haut(), "orange")
    imprime("I7", "Demi-bec inférieur", "bec", bec_bas(), "orange")
    P.append(Piece("A14", "Anneau de 12 LED (œil gauche)", "tete", "achat", "-", Pos(OEIL[0], 41.5, OEIL[1]) * Rot(90, 0, 0) * (Cylinder(13, 3) - Cylinder(8.5, 5)), masse=4, couleur="cyan"))
    achat("A16", "Pupille (PMMA noir)", "tete", Pos(OEIL[0], 41.5, OEIL[1]) * Rot(90, 0, 0) * Cylinder(8, 3), 1, "noir")
    imprime("I8", "Monocle", "tete", Pos(OEIL[0], -44.5, OEIL[1]) * Rot(90, 0, 0) * monocle(), "acier")
    P.append(Piece("A15", "Anneau de 12 LED (monocle)", "tete", "achat", "-", Pos(OEIL[0], -46, OEIL[1]) * Rot(90, 0, 0) * Cylinder(13, 2), masse=4, couleur="magenta", instance=1))

    # Mousse
    corps = tranches_corps()
    for i, t in enumerate(corps, 1):
        P.append(Piece(f"F{i}", f"Corps, tranche {i}", "base", "mousse", "xps", t, couleur="noir" if i == 1 else "jaune"))
    P.append(Piece("F5", "Queue", "base", "mousse", "xps", queue(corps), couleur="jaune"))
    for cote, n in ((1, 1), (-1, 2)):
        dedans, dehors = tranches_tete(cote)
        P.append(Piece("F6", "Tête, tranche du milieu", "tete", "mousse", "xps", dedans, couleur="jaune", instance=n))
        P.append(Piece("F7", "Tête, joue", "tete", "mousse", "xps", dehors, couleur="jaune" if cote > 0 else "graphite", instance=n))

    # Habillage
    jupe = bande(*JUPE)
    for i, a in enumerate(ANGLES_PALMES, 1):
        P.append(Piece("E5", "Palme", "base", "eva", "eva", bande(36, 92, []) & prisme_palme(a), couleur="orange", instance=i))
        jupe -= prisme_palme(a)
    P.append(Piece("E1", "Jupe", "base", "eva", "eva", jupe, couleur="noir"))
    P.append(Piece("E2", "Ceinture des télémètres", "base", "eva", "eva", bande(*CEINTURE), couleur="noir"))
    trappe = Pos(R_PLATE + 1.5, 0, 74) * Box(20, 69, 31) & Pos(0, 0, 74) * (Cylinder(R_PLATE + 3, 31) - Cylinder(R_PLATE, 40))
    P.append(Piece("E3", "Trappe de la batterie (aimants)", "base", "eva", "eva", trappe, couleur="graphite"))
    achat("A17", "Ruban de LED sur la tranche de L2", "base", Pos(0, 0, 95) * (Cylinder(R_PLATE + 2, 5) - Cylinder(R_PLATE, 10)), 12, "cyan")
    for cote, n in ((1, 1), (-1, 2)):
        miroir = (lambda f: f) if cote > 0 else (lambda f: mirror(f, Plane.XZ))
        P.append(Piece("E4", "Aile", "base", "eva", "eva", miroir(aile()), couleur="noir", instance=n))
        achat("A18", "Cordon LED Ø 4, contour d'aile (0,38 m)", "base", miroir(neon_aile(AILE + AILE[:1])), 5, "magenta", n=n)
        for k, trait in enumerate(TRAITS_AILE):
            achat(f"A{19 + k}", f"Cordon LED Ø 4, plume {k + 1} ({(0.11, 0.06)[k]:.2f} m)".replace("0.", "0,"), "base", miroir(neon_aile(trait)), 1.5, "cyan", n=n)
    achat("A21", "Cordon LED Ø 4, ligne de flottaison (0,72 m)", "base", ligne_flottaison(), 9, "magenta")
    for i, a in enumerate(ARCS_SOL, 1):
        achat("A22", "Ruban de LED sous le châssis (60 mm)", "base", neon_sol(a), 2, "violet", n=i)
    for ref, k, y, n in (("L10", 0, 0, 1), ("L11", 1, 9, 1), ("L11", 1, -9, 2)):
        laser(ref, "Lame de houppe", "tete", houppe(k), 0, "pmma", T_THIN, "magenta" if k == 0 else "cyan", lame(houppe(k), y, *SOMMET), n)
    for ref, k, y, n in (("L12", 0, 0, 1), ("L13", 1, 13, 1), ("L13", 1, -13, 2)):
        laser(ref, "Boucle de queue" if k == 0 else "Lame de queue", "base", lame_queue(k), 0, "pmma", T_THIN, "magenta" if k == 0 else "cyan", lame(lame_queue(k), y), n)
    return P


if __name__ == "__main__":
    for p in assemblage():
        b = p.forme.bounding_box()
        print(f"{p.ref:4s} {p.nom:42s} {p.groupe:6s} {p.grammes:6.1f} g  x {b.min.X:6.1f} {b.max.X:6.1f}  y {b.min.Y:6.1f} {b.max.Y:6.1f}  z {b.min.Z:6.1f} {b.max.Z:6.1f}")
