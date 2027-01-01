"""Plan d'ensemble coté (A3) à partir des vues orthographiques de rendu.py (plan_cote, plan_coupe, plan_face, plan_dessus)."""
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import pieces as m

ICI = pathlib.Path(__file__).parent
V = pathlib.Path(sys.argv[1])
info = json.loads((ICI / "verification.json").read_text(encoding="utf-8"))
fig = plt.figure(figsize=(16.54, 11.69))


def vue(nom, x, y, titre, z=True):
    a = fig.add_axes([x, y, .36, .43])
    a.imshow(plt.imread(V / f"plan_{nom}.png"), extent=(-200, 200, -20, 380) if z else (-200, 200, -200, 200))
    a.set_xlim(-215, 215)
    a.set_ylim((-70, 385) if z else (-225, 215))
    a.set_aspect("equal")
    a.axis("off")
    a.set_title(titre, fontsize=11, weight="bold", loc="left")
    if z:
        a.plot([-200, 200], [0, 0], "k", lw=.8)
    return a


def h(a, x0, x1, y, y0, texte):
    for x in (x0, x1):
        a.plot([x, x], [y0, y - 3], color="#456", lw=.5)
    a.annotate("", (x0, y), (x1, y), arrowprops={"arrowstyle": "<->", "color": "#123", "lw": .8, "shrinkA": 0, "shrinkB": 0})
    a.text((x0 + x1) / 2, y + 3, texte, ha="center", fontsize=8)


def v(a, z0, z1, x, x0, texte):
    for z in (z0, z1):
        a.plot([x0, x], [z, z], color="#456", lw=.5)
    a.annotate("", (x, z0), (x, z1), arrowprops={"arrowstyle": "<->", "color": "#123", "lw": .8, "shrinkA": 0, "shrinkB": 0})
    a.text(x - 3, (z0 + z1) / 2, texte, rotation=90, va="center", ha="right", fontsize=8)


def note(a, p, t, texte):
    a.annotate(texte, p, t, fontsize=7.5, ha="left" if t[0] > 0 else "right", va="center", arrowprops={"arrowstyle": "-", "color": "#b03", "lw": .7})


a = vue("cote", .04, .51, "Côté droit")
haut = max(c[2] for c in info["criteres"] if "Hauteur" in c[1])
h(a, -119.5, 119.5, -38, 36, "Ø 239")
v(a, 0, haut, -195, -10, f"{haut:.0f}")
h(a, -158, 159.6, -56, 180, "318")
v(a, 0, 214, -175, 20, "214")
v(a, 0, 30, 165, 119, "30")
a.text(165, -14, "sous les moteurs", ha="center", fontsize=7)
v(a, 0, 131, 190, 117, "131")
a = vue("face", .44, .51, "Face")
note(a, (30, 145), (125, 185), "caméras\nz 145, entraxe 60")
note(a, (0, 105), (128, 105), "télémètres\nz 105")
note(a, (56, 60), (128, 62), "capteurs de sol\nz 60, 30° + n x 60°")
h(a, -40, 49, 368, 300, "89")
a = vue("coupe", .04, .03, "Mécanique (sans mousse ni habillage), côté droit")
for z, t in ((m.P1, "L1 : dessous à 54"), (m.P2, "L2 : 93"), (m.P3, "L3 : 127"), (m.Z_BRIDGE, "L4 : 156")):
    note(a, (-114 if z < 150 else m.X0 - 36, z + 2), (-135, z + 2), t)
for (x, z), t, dz in ((m.J2, "M5, inclinaison du cou", 0), (m.J3, "M6, hochement", -12), (m.J4, "M7, bec", 48)):
    a.plot([x], [z], "o", ms=5, mfc="w", mec="#b03")
    note(a, (x, z), (135, z + dz), f"{t}\nx {x:.0f}, z {z:.0f}")
note(a, (m.X0, 145), (135, 160), f"M4, rotation du cou\nx {m.X0:.0f}")
h(a, -m.WHEEL_OFFSET, 0, -38, 40, "90")
a = vue("dessus", .44, .03, "Dessus", z=False)
a.add_patch(plt.Circle((0, 0), 120, fill=False, ls="--", color="#b03", lw=1))
note(a, (85, -85), (135, -140), "corps : Ø 240")
a.add_patch(plt.Circle((0, 0), 160, fill=False, ls=":", color="#b03", lw=1))
note(a, (113, 113), (135, 150), "tête et queue : Ø 320")
a.text(168, 0, "AVANT >", fontsize=8)
f = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")
fig.text(.825, .93, "CANARD", fontsize=20, weight="bold")
fig.text(.825, .90, "Plan d'ensemble · cotes en mm", fontsize=9)
fig.text(.825, .86, "\n".join([
    f"Masse estimée : {f(info['masse_g'] / 1000, 2)} kg", f"Centre de gravité : z {info['cg_mm'][2]:.0f} mm", f"Tête et bec : {info['masse_tete_g']:.0f} g", "",
    "Courses depuis la posture de roulage", *(f"  {n} : {c[0]}° à +{c[1]}°" for n, c in (("M4 rotation", m.COURSES["lacet"]), ("M5 cou", m.COURSES["cou"]), ("M6 tête", m.COURSES["tete"]), ("M7 bec", m.COURSES["bec"]))),
    f"  bec fermé si M5 + M6 > {m.SALUT}°", "", "Structure : contreplaqué 4 et 3 mm (laser)", "Lames : PMMA fluorescent 3 mm (laser)", "Mécanismes et bec : PLA (impression 3D)",
    "Corps et tête : XPS, plaques de 20 mm", "Jupe, ceinture, ailes, palmes : EVA 3 mm", "Néons : cordon LED souple Ø 4 et rubans", "", "Fabrication : mecanique/README.md", "Source : mecanique/pieces.py"]), fontsize=8.5, va="top", linespacing=1.6)
fig.savefig(ICI / "plan_ensemble.pdf")
fig.savefig(ICI / "rendus" / "plan_ensemble.png", dpi=110)
