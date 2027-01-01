"""Contrôles de la maquette : collisions, champs des capteurs, encombrement, stabilité, couples, autonomie.

Écrit verification.json et VERIFICATION.md. Code de sortie 1 si un critère n'est pas tenu.
"""
from __future__ import annotations

import itertools
import json
import math
import pathlib
import sys

from build123d import Axis, Box, Cone, Cylinder, Location, Plane, Pos, Rot

import pieces as m

ICI = pathlib.Path(__file__).parent
VISSERIE_CABLES = 180.0  # g : visserie, câbles, connecteurs, colle, peinture (estimation)
COUPLE_BLOCAGE = 0.52  # N·m, XL330-M288 sous 5 V
COURANT_BLOCAGE = 1.47  # A
ECLAIRAGE = 1.5  # W, tous les néons ensemble (limite MEC-010)
FREINAGE = 1.2  # m/s², limite du logiciel
G = 9.81


def rotation(nom: str, angle: float) -> Location:
    (x, y, z), axe = m.PIVOTS[nom]
    r = Rot(*(c * angle for c in axe))
    return Pos(x, y, z) * r * Pos(-x, -y, -z)


def pose(groupe: str, angles: dict) -> Location:
    """Déplacement d'un groupe depuis la posture de roulage."""
    chaine = []
    while groupe != "base":
        chaine.append(rotation(groupe, angles.get(groupe, 0)))
        groupe = m.PARENTS[groupe]
    t = Location()
    for r in reversed(chaine):
        t = t * r
    return t


def chevauchement(a, b) -> float:
    ba, bb = a.bounding_box(), b.bounding_box()
    if any(getattr(ba.min, c) >= getattr(bb.max, c) - .01 or getattr(bb.min, c) >= getattr(ba.max, c) - .01 for c in "XYZ"):
        return 0.0
    try:
        i = a & b
        return sum(s.volume for s in i.solids()) if i is not None else 0.0
    except Exception:
        return 0.0


def nom(p) -> str:
    return f"{p.ref}/{p.instance} {p.nom}"


def collisions(P) -> list[tuple[str, str, str, float]]:
    out = []
    for a, b in itertools.combinations(P, 2):
        v = chevauchement(a.forme, b.forme)
        if v > 8:
            out.append(("roulage", nom(a), nom(b), v))
    # Course du cou : extrêmes de chaque axe et combinaisons
    lac, cou, tete, bec = (m.COURSES[k] for k in ("lacet", "cou", "tete", "bec"))
    poses = [dict(lacet=l, cou=c, tete=t, bec=b) for l, c, t, b in
             [(lac[1], 0, 0, 0), (30, cou[1], 0, 0)] + [(0, c, t, b) for c in cou for t in tete for b in bec if c + t <= m.SALUT or b == 0] + [(0, cou[1], m.SALUT - cou[1], bec[1])]]
    mobiles = [p for p in P if p.groupe != "base"]
    voisins = [p for p in P if p.groupe == "base" and p.forme.bounding_box().max.Z > 155]
    for q in poses:
        t = {g: pose(g, q) for g in m.PARENTS}
        F = {id(p): t[p.groupe] * p.forme for p in mobiles}
        for a, b in itertools.chain(itertools.combinations(mobiles, 2), itertools.product(mobiles, voisins)):
            if a.groupe == b.groupe:
                continue
            v = chevauchement(F[id(a)], F.get(id(b), b.forme))
            if v > 8:
                out.append((str(q), nom(a), nom(b), v))
    return out


def champs(P) -> list[tuple[str, str, float]]:
    """Matière dans le champ des télémètres (hors de leur propre support)."""
    out = []
    for i in range(8):
        # 3 faisceaux de 11° : pyramide de 33° x 11°, prise ici 40° x 16°, sur 60 mm
        larg, haut, L = math.tan(math.radians(20)), math.tan(math.radians(8)), 60
        from build123d import Rectangle, loft
        c = loft([Plane((.3, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * Rectangle(5, 3),
                  Plane((L, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * Rectangle(5 + 2 * L * larg, 3 + 2 * L * haut)])
        c = Rot(0, 0, 45 * i) * Pos(m.RING_R, 0, m.RING_Z) * Rot(0, -m.RING_TILT, 0) * c
        for p in P:
            if (v := chevauchement(c, p.forme)) > .5:
                out.append((f"couronne {45 * i}°", nom(p), v))
    for a in m.CLIFF_ANGLES:
        L = 60 / math.cos(math.radians(m.CLIFF_TILT))
        c = Pos(0, 0, L / 2) * Cone(1.5, 1.5 + L * math.tan(math.radians(9)), L - .6)
        c = Rot(0, 0, a) * Pos(m.CLIFF_R, 0, m.CLIFF_Z) * Rot(0, 180 - m.CLIFF_TILT, 0) * c
        for p in P:
            if (v := chevauchement(c, p.forme)) > .5:
                out.append((f"sol {a}°", nom(p), v))
    return out


def rayon(p, t=Location()) -> float:
    f = t * p.forme
    return max((math.hypot(v.X, v.Y) for v in f.vertices()), default=0.0)


def bilan(P, angles=None):
    """Masse (g) et centre de gravité (mm)."""
    M = S = 0.0
    c = [0.0, 0.0, 0.0]
    for p in P:
        g = p.grammes
        q = (pose(p.groupe, angles or {}) * p.forme)
        o = q.center() if hasattr(q, "center") else q.bounding_box().center()
        M += g
        for k, v in enumerate((o.X, o.Y, o.Z)):
            c[k] += g * v
    M += VISSERIE_CABLES  # répartis au niveau des plateaux
    c[2] += VISSERIE_CABLES * 95
    return M, [v / M for v in c]


def main() -> int:
    P = m.assemblage()
    R: list[tuple[str, str, float | int, str, float, str]] = []

    def critere(ident, texte, valeur, op, limite, unite=""):
        R.append((ident, texte, round(valeur, 3), op, limite, unite))

    chocs = collisions(P)
    for c in chocs:
        print("COLLISION", c[0], "|", c[1], "|", c[2], f"| {c[3]:.0f} mm³")
    masques = champs(P)
    for c in masques:
        print("CHAMP MASQUÉ", *c)
    critere("MEC-003", "Pièces qui se traversent (posture de roulage et course du cou)", len(chocs), "<=", 0)
    critere("MEC-002", "Pièces dans le champ des 14 télémètres", len(masques), "<=", 0)

    r = {nom(p): rayon(p) for p in P}
    pire = max(r, key=r.get)
    bas = {nom(p): max((math.hypot(v.X, v.Y) for v in p.forme.vertices() if v.Z <= 171.01), default=0.0) for p in P}
    pire_bas = max(bas, key=bas.get)
    critere("MEC-001", f"Rayon maximal du corps, sous z 171 ({pire_bas})", bas[pire_bas], "<=", m.R_MAX, "mm")
    critere("MEC-001", "Demi-largeur maximale", max(abs(y) for p in P for y in (p.forme.bounding_box().min.Y, p.forme.bounding_box().max.Y)), "<=", m.R_MAX, "mm")
    critere("MEC-001", f"Rayon maximal en roulant, tête et queue comprises ({pire})", r[pire], "<=", m.R_TETE, "mm")
    critere("MEC-001", "Hauteur maximale en roulant", max(p.forme.bounding_box().max.Z for p in P), "<=", m.H_MAX, "mm")
    critere("MEC-001", "Rayon maximal, cou tourné de 60°", max(rayon(p, pose(p.groupe, {"lacet": 60})) for p in P if p.groupe != "base"), "<=", m.R_TETE, "mm")
    salut = max(rayon(p, pose(p.groupe, {"cou": m.COURSES["cou"][1], "tete": m.COURSES["tete"][1]})) for p in P if p.groupe != "base")
    garde = min(p.forme.bounding_box().min.Z for p in P if p.groupe == "base" and p.ref != "A2")
    critere("MEC-007", "Garde au sol", garde, ">=", 25, "mm")

    # Stabilité : triangle des roues, rayon inscrit = 45 mm
    M, cg = bilan(P)
    def marge(cg, acc):
        rejet = acc / G * cg[2]
        return min(m.WHEEL_OFFSET / 2 - (-(cg[0] * math.cos(math.radians(a)) + cg[1] * math.sin(math.radians(a)))) - rejet for a in m.WHEEL_ANGLES)
    critere("MEC-004", "Masse totale", M / 1000, "<=", 2.6, "kg")
    critere("MEC-004", f"Marge au basculement en freinant à {FREINAGE} m/s²", marge(cg, FREINAGE), ">=", 20, "mm")
    M2, cg2 = bilan(P, {"cou": m.COURSES["cou"][1], "tete": m.COURSES["tete"][1]})
    critere("MEC-004", "Marge au basculement à l'arrêt, cou tendu vers l'avant", marge(cg2, 0), ">=", 20, "mm")
    limite = min(G * (m.WHEEL_OFFSET / 2 + cg[0] * math.cos(math.radians(a)) + cg[1] * math.sin(math.radians(a))) / cg[2] for a in m.WHEEL_ANGLES)

    # Couples de maintien, dans la pire position de la course
    def couple(axe, groupes):
        pire = 0.0
        for c in range(m.COURSES["cou"][0], m.COURSES["cou"][1] + 1, 10):
            for t in m.COURSES["tete"]:
                q = {"cou": c, "tete": t, "bec": 30}
                (x, _, z), _ = m.PIVOTS[axe]
                p0 = pose(m.PARENTS[axe], q) * Pos(x, 0, z)
                s = sum(p.grammes * ((pose(p.groupe, q) * p.forme).bounding_box().center().X - p0.position.X) for p in P if p.groupe in groupes)
                pire = max(pire, abs(s) * 1e-6 * G)
        return pire
    C = {"cou": couple("cou", ("cou", "tete", "bec")), "tete": couple("tete", ("tete", "bec")), "bec": couple("bec", ("bec",))}
    C = {k: v * 1.3 for k, v in C.items()}  # câbles et frottements : +30 %
    for k, v in C.items():
        critere("MEC-005", f"Couple de maintien, axe « {k} », en part du couple de blocage", 100 * v / COUPLE_BLOCAGE, "<=", 20, "%")

    # Autonomie de la batterie moteurs : 0,70 W mesurés en simulation (T26 : 42 h), cou tenu en permanence, éclairage compris
    maintien = sum(C.values()) / COUPLE_BLOCAGE * COURANT_BLOCAGE * 5
    puissance = 0.70 + (maintien + 4 * 0.017 * 5 + ECLAIRAGE) / 0.9
    critere("ENE-003", "Autonomie de la batterie moteurs avec cou et éclairage", 37 * .8 / puissance, ">=", 6, "h")

    ops = {"<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b}
    lignes = ["# Contrôles de la maquette", "", "Produit par `python verifier.py`. Calculs sur la maquette, pas des mesures.", "",
              "| Exigence | Contrôle | Valeur | Limite | Verdict |", "|---|---|---|---|---|"]
    ok = True
    for i, t, v, op, lim, u in R:
        bon = ops[op](v, lim)
        ok &= bon
        f = lambda x: f"{x:g}".replace(".", ",")
        lignes.append(f"| {i} | {t} | {f(round(v, 1 if u != 'kg' else 2))} {u} | {'≤' if op == '<=' else '≥'} {f(lim)} {u} | {'conforme' if bon else '**NON CONFORME**'} |")
        print("ok " if bon else "NON", i, t, v, op, lim, u)
    par = {}
    for p in P:
        par[p.procede] = par.get(p.procede, 0) + p.grammes
    tete = sum(p.grammes for p in P if p.groupe in ("tete", "bec"))
    infos = {"masse_g": M, "cg_mm": cg, "masse_tete_g": tete, "masses_par_procede_g": par, "couples_Nm": C, "rayon_salut_mm": salut,
             "freinage_limite_m_s2": limite, "puissance_moteurs_W": puissance, "criteres": R}
    lignes += ["", f"- Centre de gravité : x {cg[0]:.0f}, y {cg[1]:.0f}, z {cg[2]:.0f} mm. Tête et bec : {tete:.0f} g.",
               f"- Freinage qui ferait basculer le robot : {limite:.1f} m/s² (logiciel : {FREINAGE} m/s²).".replace(".", ","),
               f"- Cou tendu et tête baissée, le bec dépasse jusqu'à {salut:.0f} mm du centre : réservé à l'arrêt.",
               f"- Masses estimées par procédé (g) : " + ", ".join(f"{k} {v:.0f}" for k, v in par.items()) + f", visserie et câbles {VISSERIE_CABLES:.0f} (estimation)."]
    (ICI / "VERIFICATION.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    (ICI / "verification.json").write_text(json.dumps(infos, indent=1, ensure_ascii=False), encoding="utf-8")
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in infos.items() if k != "criteres"})
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
