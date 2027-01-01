"""Maillages pour le rendu et la visionneuse : un STL par pièce, dans la posture de roulage."""
import json
import pathlib
import sys

from build123d import export_stl

import pieces as m

sortie = pathlib.Path(sys.argv[1])
sortie.mkdir(parents=True, exist_ok=True)
liste = []
for i, p in enumerate(m.assemblage()):
    export_stl(p.forme, str(sortie / f"{i:03d}.stl"), tolerance=.08, angular_tolerance=.25)
    liste.append({"i": i, "ref": p.ref, "nom": p.nom, "groupe": p.groupe, "procede": p.procede, "matiere": p.matiere, "couleur": p.couleur})
(sortie / "pieces.json").write_text(json.dumps({"pieces": liste, "pivots": m.PIVOTS, "parents": m.PARENTS, "courses": m.COURSES}, ensure_ascii=False), encoding="utf-8")
