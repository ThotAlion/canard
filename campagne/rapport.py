"""Rapports : RESULTAT.md de chaque essai et RAPPORT.md avec la couverture du RBE."""
from __future__ import annotations

import datetime
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SYMBOLES = {"<=": "≤", ">=": "≥", "==": "="}


def texte(v) -> str:
    if isinstance(v, bool):
        return "oui" if v else "non"
    if isinstance(v, float):
        return f"{v:.3g}".replace(".", ",") if abs(v) < 100 else f"{v:.0f}"
    return str(v)


def tableau(criteres) -> list[str]:
    lignes = ["| Exigence | Critère | Mesuré | Attendu | Verdict |", "|---|---|---|---|---|"]
    for c in criteres:
        unite = f" {c['unite']}" if c["unite"] else ""
        lignes.append(f"| {c['exigence']} | {c['description']} | {texte(c['valeur'])}{unite} | "
                      f"{SYMBOLES[c['operateur']]} {texte(c['limite'])}{unite} | {'conforme' if c['ok'] else '**NON CONFORME**'} |")
    return lignes


def resultat_md(dossier: pathlib.Path, r: dict) -> None:
    t0 = r["notes"][0][0] if r["notes"] else 0
    lignes = [f"# {dossier.name[:3]} – {r['titre']}", "", f"**{r['verdict']}** · essai du {r['date']} · monde « {r['monde']} »", "",
              " ".join(r["procedure"].split()), "", "[Voir la vidéo](video.mp4) · [Procédure](essai.py)", ""]
    if r.get("erreur"):
        lignes += ["## Erreur", "", "```", r["erreur"].strip(), "```", ""]
    lignes += ["## Critères", "", *tableau(r["criteres"]), "", "## Déroulement", "",
               "| Temps | Étape |", "|---|---|"]
    lignes += [f"| {str(round(t - t0, 1)).replace('.', ',')} s | {n} |" for t, n in r["notes"]]
    lignes += ["", "## Mesures", "", "```json", json.dumps(r["mesures"], ensure_ascii=False, indent=1), "```", "",
               f"Facteur temps réel du simulateur : {texte(r['temps_reel'][0])} en moyenne, {texte(r['temps_reel'][1])} sur la pire seconde.", ""]
    (dossier / "RESULTAT.md").write_text("\n".join(lignes), encoding="utf-8", newline="\n")


def exigences() -> list[tuple[str, str, str]]:
    """(identifiant, énoncé, moyens de vérification) lus dans le RBE."""
    out = []
    for ligne in (ROOT / "docs" / "RBE.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| ([A-Z]{3}-\d{3}) \| (.+?) \| .+ \| ([IATSE, ]+) \|$", ligne)
        if m:
            out.append(m.groups())
    return out


def tests_unitaires() -> tuple[bool, str, set[str]]:
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    source = (ROOT / "tests" / "test_robot.py").read_text(encoding="utf-8")
    ids = set()
    for ligne in source.splitlines():
        if "#" in ligne and re.match(r"(def|@pytest)", ligne):
            ids |= set(re.findall(r"[A-Z]{3}-\d{3}", ligne.split("#", 1)[1]))
    bilan = next((l for l in reversed(p.stdout.splitlines()) if "passed" in l or "failed" in l), "échec du lancement")
    return p.returncode == 0, bilan.strip(" ="), ids


def rapport_md(dossiers: list[pathlib.Path]) -> dict:
    resultats = {d: json.loads((d / "resultat.json").read_text(encoding="utf-8"))
                 for d in dossiers if (d / "resultat.json").exists()}
    unitaires_ok, bilan, unitaires = tests_unitaires()
    conformes = sum(r["verdict"] == "CONFORME" for r in resultats.values())
    lignes = ["# Campagne d'essais en simulation", "",
              f"Rapport produit le {datetime.date.today():%Y-%m-%d} par `python -m campagne`. "
              f"Exigences : [RBE](../docs/RBE.md).", "",
              f"**{conformes} essais conformes sur {len(dossiers)}** · tests unitaires : {bilan}", "",
              "Ces résultats valent pour le modèle simulé. Ils ne remplacent pas les essais sur le robot réel (« E » dans le RBE), "
              "dont aucun n'a encore été fait.", "", "## Essais", "",
              "| Essai | Exigences | Verdict | Vidéo |", "|---|---|---|---|"]
    couverture: dict[str, list[tuple[str, bool]]] = {}
    for d in dossiers:
        r = resultats.get(d)
        if not r:
            lignes.append(f"| {d.name} | | non exécuté | |")
            continue
        ids = list(dict.fromkeys(c["exigence"] for c in r["criteres"]))
        for i in ids:
            ok = r["verdict"] in ("CONFORME", "NON CONFORME") and all(c["ok"] for c in r["criteres"] if c["exigence"] == i)
            couverture.setdefault(i, []).append((d.name[:3], ok))
        verdict = r["verdict"].lower() if r["verdict"] == "CONFORME" else f"**{r['verdict']}**"
        video = f"[mp4](essais/{d.name}/video.mp4)" if (d / "video.mp4").exists() else "–"
        lignes.append(f"| [{d.name[:3]} – {r['titre']}](essais/{d.name}/RESULTAT.md) | {', '.join(ids)} | {verdict} | {video} |")
    ecarts = [(d, c) for d, r in resultats.items() for c in r["criteres"] if not c["ok"]]
    if ecarts:
        lignes += ["", "## Écarts", ""]
        lignes += [f"- **{c['exigence']}** ({d.name[:3]}) : {c['description']} = {texte(c['valeur'])} {c['unite']}, "
                   f"attendu {SYMBOLES[c['operateur']]} {texte(c['limite'])}" for d, c in ecarts]
    lignes += ["", "## Couverture des exigences", "",
               "Une exigence notée « inspection » ou « essai réel » reste à vérifier par ce moyen.", "",
               "| Exigence | Simulation | Test unitaire | Reste à faire |", "|---|---|---|---|"]
    manquantes = []
    for i, _, moyens in exigences():
        moyens = {m.strip() for m in moyens.split(",")}
        essais = couverture.get(i, [])
        sim = ", ".join(f"{t} {'conforme' if ok else '**non conforme**'}" for t, ok in essais) or "–"
        unit = ("conforme" if unitaires_ok else "**échec**") if i in unitaires else "–"
        reste = [n for m, n in (("I", "inspection"), ("A", "analyse"), ("E", "essai réel")) if m in moyens]
        if "S" in moyens and not essais:
            reste.append("**simulation manquante**")
            manquantes.append(i)
        if "T" in moyens and i not in unitaires:
            reste.append("**test unitaire manquant**")
            manquantes.append(i)
        lignes.append(f"| {i} | {sim} | {unit} | {', '.join(reste) or '–'} |")
    (ROOT / "campagne" / "RAPPORT.md").write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="\n")
    return {"conformes": conformes, "total": len(dossiers), "manquantes": manquantes, "ecarts": len(ecarts), "unitaires": bilan}
