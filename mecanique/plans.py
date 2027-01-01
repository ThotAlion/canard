"""Fichiers de fabrication : DXF (laser), STL et STEP (impression, maquette), PDF à l'échelle 1 (mousse, EVA)."""
from __future__ import annotations

import collections
import csv
import math
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from build123d import Axis, Compound, ExportDXF, Location, Plane, Pos, Rot, Unit, export_step, export_stl
from ezdxf.enums import TextEntityAlignment
import ezdxf
from matplotlib.backends.backend_pdf import PdfPages

import pieces as m

ICI = pathlib.Path(__file__).parent
MM = 1 / 25.4
MATIERES = {"contreplaque": "contreplaqué bouleau", "pmma": "PMMA (acrylique) fluorescent"}


def dossier(nom) -> pathlib.Path:
    d = ICI / nom
    d.mkdir(exist_ok=True)
    return d


# --- Laser ---

def aretes(face):
    """Contours d'une face en primitives (cercles exacts, segments, arcs discrétisés finement)."""
    for fil in [face.outer_wire(), *face.inner_wires()]:
        e = fil.edges()
        if len(e) == 1 and e[0].geom_type.name == "CIRCLE":
            yield "cercle", (e[0].arc_center.X, e[0].arc_center.Y, e[0].radius)
            continue
        pts = []
        for a in fil.order_edges():
            n = 1 if a.geom_type.name == "LINE" else max(4, int(a.length / 0.6))
            pts += [a.position_at(i / n) for i in range(n)]
        yield "ligne", [(q.X, q.Y) for q in pts]


def tracer(msp, face, dx, dy, texte):
    for genre, d in aretes(face):
        if genre == "cercle":
            msp.add_circle((d[0] + dx, d[1] + dy), d[2], dxfattribs={"layer": "DECOUPE"})
        else:
            msp.add_lwpolyline([(x + dx, y + dy) for x, y in d], close=True, dxfattribs={"layer": "DECOUPE"})
    b = face.bounding_box()
    msp.add_text(texte, height=3, dxfattribs={"layer": "REPERE"}).set_placement((b.min.X + dx, b.min.Y + dy - 4.5), align=TextEntityAlignment.LEFT)


def document():
    d = ezdxf.new("R2010", units=ezdxf.units.MM)
    d.layers.add("DECOUPE", color=1)
    d.layers.add("REPERE", color=5)
    return d


def laser(P):
    uniques, quantites = {}, collections.Counter()
    for p in P:
        if p.procede == "laser":
            uniques.setdefault(p.ref, p)
            quantites[p.ref] += 1
    for f in dossier("laser").glob("*.dxf"):
        f.unlink()
    lots = collections.defaultdict(list)
    for ref, p in uniques.items():
        d = document()
        faces = [f for f in p.dessin.faces()]
        assert len(faces) == 1, (ref, len(faces))
        tracer(d.modelspace(), faces[0], 0, 0, f"{ref} x{quantites[ref]}")
        d.saveas(ICI / "laser" / f"{ref}_{p.epaisseur:g}mm_{p.matiere}_x{quantites[ref]}.dxf")
        lots[p.matiere + ("_" + p.couleur if p.matiere == "pmma" else ""), p.epaisseur].extend([(ref, faces[0])] * quantites[ref])
    # Planches de 600 x 400, rangées par étagères
    L, H, jeu, feuilles = 600, 400, 9, []
    for (mat, ep), lot in lots.items():
        lot.sort(key=lambda t: -t[1].bounding_box().size.Y)
        k = 0
        while lot:
            d, x, y, rang, reste = document(), jeu, jeu, 0, []
            d.modelspace().add_lwpolyline([(0, 0), (L, 0), (L, H), (0, H)], close=True, dxfattribs={"layer": "REPERE"})
            for ref, f in lot:
                b = f.bounding_box()
                w, h = b.size.X, b.size.Y
                if x + w + jeu > L:
                    x, y, rang = jeu, y + rang + jeu, 0
                if y + h + jeu > H or x + w + jeu > L:
                    reste.append((ref, f))
                    continue
                tracer(d.modelspace(), f, x - b.min.X, y - b.min.Y, ref)
                x, rang = x + w + jeu, max(rang, h)
            k += 1
            assert len(reste) < len(lot), "pièce plus grande que la planche"
            nom = f"PLANCHE_{mat}_{ep:g}mm_{k}.dxf"
            d.saveas(ICI / "laser" / nom)
            feuilles.append(nom)
            lot = reste
    return feuilles


# --- Impression ---

PLATEAU = {"I1": Rot(-90, 0, 0), "I2": Rot(0, 90, 0), "I3": Rot(0, 0, 0), "I7": Rot(180, 0, 0)}  # face d'appui


def impression(P):
    for f in dossier("impression").glob("*.stl"):
        f.unlink()
    vus = collections.Counter(p.ref for p in P if p.procede == "impression")
    fonctions = {"I1": m.berceau, "I2": m.etrier_bec, "I3": m.equerre_roue, "I4": m.support_couronne, "I5": m.support_sol,
                 "I6": m.bec_haut, "I7": m.bec_bas, "I8": m.monocle, "I9": m.moyeu}
    for ref, n in vus.items():
        p = next(q for q in P if q.ref == ref)
        forme = fonctions[ref]() if ref in fonctions else m.Cylinder(4.5, 29) - m.Cylinder(1.6, 40)
        forme = PLATEAU.get(ref, Location()) * forme
        forme = Pos(0, 0, -forme.bounding_box().min.Z) * forme
        assert len(forme.solids()) == 1, (ref, "pièce en plusieurs morceaux", len(forme.solids()))
        nom = p.nom.lower().translate(str.maketrans("éèêàç' ", "eeeac__"))
        export_stl(forme, str(ICI / "impression" / f"{ref}_{nom}_x{n}.stl"), tolerance=.05, angular_tolerance=.2)
    e = []
    for p in P:
        f = p.forme if isinstance(p.forme, Compound) else Compound(children=[p.forme])
        f = Compound(f.wrapped)
        f.label = f"{p.ref}-{p.instance} {p.nom}"
        e.append(f)
    export_step(Compound(label="canard", children=e), str(ICI / "canard.step"))


# --- Gabarits papier, échelle 1 ---

class Feuille:
    """Page A4 paysage dont les axes sont gradués en millimètres réels."""

    def __init__(self, pdf, titre, note, x0, y0):
        self.pdf = pdf
        self.fig = plt.figure(figsize=(297 * MM, 210 * MM))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(x0, x0 + 297)
        self.ax.set_ylim(y0, y0 + 210)
        self.ax.axis("off")
        self.x0, self.y0 = x0, y0
        self.ax.text(x0 + 12, y0 + 197, titre, fontsize=13, weight="bold", va="top")
        self.ax.text(x0 + 12, y0 + 189, note, fontsize=8, va="top", linespacing=1.35)
        self.ax.plot([x0 + 185, x0 + 285], [y0 + 10, y0 + 10], "k", lw=.8)
        for k in range(11):
            self.ax.plot([x0 + 185 + 10 * k] * 2, [y0 + 10, y0 + (14 if k % 5 == 0 else 12)], "k", lw=.6)
        self.ax.text(x0 + 235, y0 + 5, "Contrôle : ce trait doit mesurer 100 mm (imprimer à 100 %, sans ajustement)", fontsize=6.5, ha="center")

    def trace(self, pts, ferme=True, **k):
        pts = list(pts) + ([pts[0]] if ferme else [])
        self.ax.plot([p[0] for p in pts], [p[1] for p in pts], **({"color": "k", "lw": .9} | k))

    def numeros(self, pts, centre, debut=1):
        for i, (x, y) in enumerate(pts, debut):
            d = math.dist((x, y), centre) or 1
            self.ax.text(x + 4 * (x - centre[0]) / d, y + 4 * (y - centre[1]) / d, str(i), fontsize=7, ha="center", va="center", color="b")

    def fin(self):
        self.pdf.savefig(self.fig)
        plt.close(self.fig)


def cercle(cx, cy, r, a0=0, a1=360):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 3)]


def gabarits_mousse():
    with PdfPages(dossier("mousse") / "gabarits_mousse_echelle_1.pdf") as pdf:
        niveaux = list(m.NIVEAUX)
        for i, z in enumerate(niveaux):
            usage = []
            if i < 4:
                usage.append(f"dessous de la tranche F{i + 1}")
            if i:
                usage.append(f"dessus de la tranche F{i}")
            f = Feuille(pdf, f"Corps, gabarit {'ABCDE'[i]} : {' et '.join(usage)}",
                        "Demi-gabarit : reporter, retourner autour de l'axe, reporter. Noir : contour extérieur. Bleu : vide central, à couper droit.\n"
                        "Les numéros se suivent d'un gabarit à l'autre : fil chaud posé sur 1 en bas et 1 en haut, puis 2 et 2, etc.", -150, -40)
            demi = m.contour_corps(z)[:6]
            f.trace([(demi[0][0], 0), *demi, (demi[-1][0], 0)], ferme=False, lw=1.2)
            f.numeros(demi, (0, 0))
            f.ax.plot([-135, 132], [0, 0], "k-.", lw=.6)
            f.ax.text(126, 2, "AVANT", fontsize=8, ha="right")
            f.ax.text(-133, 2, "axe de symétrie", fontsize=6.5)
            cx, r = (m.X0 - 5, 44) if z < 171 else (m.X0, 33)
            f.trace(cercle(cx, 0, r, 0, 180), ferme=False, color="b")
            if z == 171:
                f.trace(cercle(m.X0 - 5, 0, 44, 0, 180), ferme=False, color="b", ls="--")
                f.ax.text(m.X0, 48, "pointillé : dessus de F2 ; plein : dessous de F3", fontsize=6.5, ha="center", color="b")
            if z in (131, 151):
                f.trace([(75, 16.5), (101, 16.5), (101, 43.5), (75, 43.5)], color="r", ls="--")
                f.ax.text(88, 12, "caméra : poche 26 x 27, z 131 à 159,\net trou Ø 15 vers l'avant à z 145" if z == 131 else "caméra : poche profonde de 8 mm", fontsize=6.5, color="r", ha="center", va="top")
            f.ax.plot([m.X0], [0], "k+", ms=9)
            f.ax.text(m.X0, -5, "axe du cou", fontsize=6.5, ha="center", va="top")
            f.fin()

        # Queue : profil et dessus
        f = Feuille(pdf, "Queue F5 : bloc de 90 x 84 x 60 mm (trois plaques collées)",
                    "Couper d'abord le profil (à gauche), puis la vue de dessus (à droite). Chanfreiner les arêtes de 3 à 6 mm.\n"
                    "Creuser ensuite le dessous au papier de verre posé sur le corps, jusqu'au contact. Rouge : fentes de 3 mm pour les lames.", -150, -40)
        prof = [(-x - 200, z - 178) for x, _, z, _ in m.QUEUE] + [(-x - 200, z - 178) for x, _, _, z in reversed(m.QUEUE)]
        f.trace(prof, lw=1.2)
        f.ax.text(-88, -12, "PROFIL (avant à gauche)", fontsize=8, ha="center")
        dessus = [(-x - 40, d + 25) for x, d, _, _ in m.QUEUE] + [(-x - 40, -d + 25) for x, d, _, _ in reversed(m.QUEUE)]
        f.trace(dessus, lw=1.2)
        for y in (0, 13, -13):
            f.trace([(68, 25 + y), (119 if y == 0 else 118, 25 + y)], ferme=False, color="r", lw=1)
        f.ax.text(74, -26, "DESSUS (avant à gauche)", fontsize=8, ha="center")
        f.fin()

        # Tête
        cx, cz = m.J3[0] + m.CENTRE_TETE[0], m.J3[1] + m.CENTRE_TETE[1]
        for y, titre, note in ((0, "Tête, gabarit T1 : face intérieure des tranches F6 (plan de symétrie)",
                                "Couper 2 plaques, en miroir. Bleu : évidement traversant (cou, moteurs, départ du bec). Rouge : fente de 1,5 mm pour la lame L10."),
                               (20, "Tête, gabarit T2 : face extérieure de F6 et face intérieure des joues F7",
                                "F6 : fil chaud entre T1 et T2. F7 : fil chaud entre T2 et T3. L'évidement bleu ne concerne que F6. Rouge : fente de L11, à 9 mm du plan de symétrie."),
                               (40, "Tête, gabarit T3 : face extérieure des joues F7",
                                "Cercles : œil Ø 26 (gauche), monocle Ø 34 (droite). Percer Ø 6 vers l'intérieur pour les fils.")):
            f = Feuille(pdf, titre, note + "\nLes numéros se correspondent de T1 à T2 et de T2 à T3.", -148, -100)
            pts = [(x - cx, z - cz) for x, z in m.contour_tete(y)]
            f.trace(pts, lw=1.2)
            f.numeros(pts, (0, 0))
            f.ax.plot([0], [0], "k+", ms=10)
            f.ax.text(75, 0, "AVANT  >", fontsize=8)
            if y < 40:
                f.trace([(x - cx, z - cz) for x, z in m.evidement_tete()], color="b")
                lam = m.houppe(0 if y == 0 else 1)
                f.trace([(v[0] + m.SOMMET[0] - cx, v[1] + m.SOMMET[1] - cz) for v in next(aretes(lam))[1]], color="r", ls="--")
            else:
                for r in (13, 17):
                    f.trace(cercle(m.OEIL[0] - cx, m.OEIL[1] - cz, r), color="r", ls="--")
            f.fin()

    with PdfPages(ICI / "mousse" / "gabarits_eva_echelle_1.pdf") as pdf:
        # Bandes développées sur leur fibre moyenne
        dev = 2 * math.pi * (m.R_PLATE + 1.5)
        def ouverture(f, a, w, z0, z1, zb, zh, x_de):
            x = x_de(a)
            z0, z1 = max(z0, zb), min(z1, zh)
            f.trace([(x - w, z0 - zb), (x + w, z0 - zb), (x + w, z1 - zb), (x - w, z1 - zb)], color="r")
        z0, z1, trous = m.JUPE
        f = Feuille(pdf, "Jupe E1 et trappe E3 : EVA de 3 mm", f"Couper 3 bandes identiques de {dev / 3:.1f} mm, à coller bout à bout au-dessus des roues. Rouge : à évider (capteurs de sol, en bas).\n"
                    "Bleu : ouverture de la batterie, sur UNE seule bande (centrée sur l'avant du robot). La trappe E3 se tient par 4 aimants Ø 5 x 2.", -148, -30)
        x_de = lambda a: math.radians(a) * (m.R_PLATE + 1.5)
        f.trace([(-dev / 6, 0), (dev / 6, 0), (dev / 6, z1 - z0), (-dev / 6, z1 - z0)], lw=1.2)
        for a in (-30, 30):
            ouverture(f, a, 13, 30, 66, z0, z1, x_de)
        f.trace([(-35, 58 - z0), (35, 58 - z0), (35, 90 - z0), (-35, 90 - z0)], color="b")
        f.trace([(-34.5, 80), (34.5, 80), (34.5, 111), (-34.5, 111)], lw=1.2)
        f.ax.text(0, 95, "Trappe E3 (x1)", ha="center", fontsize=8)
        f.ax.text(0, 8, "milieu = entre deux roues", ha="center", fontsize=7)
        f.fin()
        f = Feuille(pdf, "Ailes E4 et palmes E5 : EVA de 3 mm", "Aile (x2, dont une en miroir) : noir, à plat ; elle se plie sur les arêtes du flanc. Magenta : cordon LED A18, sur le bord. Cyan : cordons A19 et A20.\n"
                    "Palme (x2) : orange, incrustée dans la jupe à 52° de l'avant de chaque côté. Reporter la palme sur la jupe et découper son logement.", -190, -130)
        plat = lambda pts: [(m.deplie(x, z)[0] - 25, m.deplie(x, z)[1] - 30) for x, z in m.subdiviser(pts, 6)]
        f.trace(plat(m.AILE + m.AILE[:1]), ferme=False, lw=1.2)
        f.trace(plat(m.AILE + m.AILE[:1]), ferme=False, lw=2.5, color="#ff0a78", alpha=.35)
        for t in m.TRAITS_AILE:
            f.trace(plat(t), ferme=False, color="#00a8ff", lw=2)
        f.ax.text(12, -38, "AVANT >", fontsize=8)
        f.ax.text(-90, -48, f"contour : {sum(math.dist(a, b) for a, b in zip(plat(m.AILE + m.AILE[:1]), plat(m.AILE + m.AILE[:1])[1:])):.0f} mm de cordon par aile", fontsize=7)
        f.trace([(x + 60, z - 130) for x, z in m.PALME], color="#e05000", lw=1.2)
        f.ax.text(60, -97, "Palme E5 (bas de la jupe : 2 mm plus bas)", fontsize=7, ha="center")
        f.fin()
        z0, z1, trous = m.CEINTURE
        f = Feuille(pdf, "Ceinture E2 : EVA de 3 mm", f"Couper 4 bandes identiques de {dev / 4:.1f} mm. Rouge : fenêtres des télémètres, à évider entièrement (rien ne doit entrer dans leur champ).", -148, -60)
        f.trace([(-dev / 8, 0), (dev / 8, 0), (dev / 8, z1 - z0), (-dev / 8, z1 - z0)], lw=1.2)
        for a in (-22.5, 22.5):
            ouverture(f, a, 14, 97, 112, z0, z1, x_de)
        f.fin()

    # Mêmes gabarits en DXF : à découper en contreplaqué de 3 mm pour guider le fil chaud
    d = document()
    x = 130
    for i, z in enumerate(m.NIVEAUX):
        tracer(d.modelspace(), (m.poly(m.contour_corps(z)) - (m.evidement(z) if z < 211 else Pos(m.X0, 0) * m.Circle(33))).face(), x, 130, f"Gabarit {'ABCDE'[i]}")
        x += 250
    for i, y in enumerate((0, 20, 40)):
        pts = [(px - cx, pz - cz) for px, pz in m.contour_tete(y)]
        tracer(d.modelspace(), m.poly(pts), 80 + 130 * i, 320, f"Gabarit T{i + 1}")
    d.saveas(ICI / "mousse" / "gabarits_fil_chaud.dxf")


def nomenclature(P):
    lignes = collections.OrderedDict()
    for p in P:
        l = lignes.setdefault((p.ref, p.nom if p.ref != "A1" else "XL330-M288-T (3 roues, 3 cou, 1 bec)"), [0, 0.0, p])
        l[0] += 1
        l[1] += p.grammes
    ordre = {"laser": 0, "impression": 1, "mousse": 2, "eva": 3, "achat": 4}
    rangs = sorted(lignes.items(), key=lambda t: (ordre[t[1][2].procede], t[0][0][0], int(t[0][0][1:])))
    with open(ICI / "nomenclature.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Repère", "Désignation", "Quantité", "Procédé", "Matière", "Épaisseur (mm)", "Masse totale estimée (g)"])
        for (ref, nom), (n, g, p) in rangs:
            w.writerow([ref, nom, n, p.procede, MATIERES.get(p.matiere, p.matiere.upper()), f"{p.epaisseur:g}" if p.epaisseur else "", f"{g:.1f}".replace(".", ",")])
    return rangs


if __name__ == "__main__":
    P = m.assemblage()
    print(laser(P))
    impression(P)
    gabarits_mousse()
    print(len(nomenclature(P)), "références")
