"""Fabrique visionneuse.html : maquette 3D autonome, articulée, à ouvrir dans un navigateur."""
import base64
import collections
import json
import pathlib
import sys

import numpy as np
import trimesh

ICI = pathlib.Path(__file__).parent
D = pathlib.Path(sys.argv[1])
THREE = ICI.parent / "sim" / "node_modules" / "three"
infos = json.loads((D / "pieces.json").read_text(encoding="utf-8"))
groupes = collections.defaultdict(list)
for p in infos["pieces"]:
    t = trimesh.load(D / f"{p['i']:03d}.stl")
    calque = "peau" if p["procede"] in ("mousse", "eva") or p["ref"] in ("A14", "A15", "A16", "I8", "A18", "A19", "A20", "A21") else "mecanique"
    groupes[p["groupe"], p["couleur"], calque].append(np.asarray(t.triangles, np.float32).reshape(-1, 3))
lots = [{"g": g, "c": c, "k": k, "p": base64.b64encode((np.concatenate(v) * 20).round().astype("<i2").tobytes()).decode()} for (g, c, k), v in groupes.items()]
b64 = lambda f: base64.b64encode(f.read_bytes()).decode()
modules = {"three": THREE / "build/three.module.js", "core": THREE / "build/three.core.js", "orbit": THREE / "examples/jsm/controls/OrbitControls.js"}
page = (ICI / "visionneuse_modele.html").read_text(encoding="utf-8")
page = page.replace("/*DONNEES*/", json.dumps({"lots": lots, "pivots": infos["pivots"], "parents": infos["parents"], "courses": infos["courses"]}))
page = page.replace("/*MODULES*/", json.dumps({k: b64(v) for k, v in modules.items() if v.exists()}))
(ICI / "visionneuse.html").write_text(page, encoding="utf-8")
print(round(len(page) / 1e6, 1), "Mo")
