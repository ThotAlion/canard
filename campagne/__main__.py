"""Campagne d'essais : python -m campagne [T01 T08 ...] [--jobs N] [--sans-video]

Chaque essai lance son propre simulateur, avec le vrai firmware et le vrai
programme du Raspberry Pi, en temps réel. Les vidéos sont rendues ensuite.
"""
from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import pathlib
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from campagne import rapport  # noqa: E402
from campagne.banc import MIN_REALTIME, MIN_REALTIME_SECOND, Banc  # noqa: E402


def charger(dossier: pathlib.Path):
    spec = importlib.util.spec_from_file_location(dossier.name, dossier / "essai.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def executer(dossier: pathlib.Path, offset: int) -> str:
    essai = charger(dossier)
    erreur = None
    b = Banc(essai.MONDE, dossier, offset)
    try:
        b.attendre_demarrage()
        b.enregistrer()
        essai.run(b)
        b.pause(0.5)
    except Exception:
        erreur = traceback.format_exc()
    finally:
        try:
            b.terminer(dossier / "trace.npz")
        except Exception:
            erreur = erreur or traceback.format_exc()
        b.fermer()
    r = b.resultat()
    if erreur or not r["criteres"]:
        verdict = "ERREUR"
    elif r["temps_reel"][0] < MIN_REALTIME or r["temps_reel"][1] < MIN_REALTIME_SECOND:
        verdict = "NON VALIDE"  # simulateur trop lent : les temps mesurés ne valent rien
    else:
        verdict = "CONFORME" if all(c["ok"] for c in r["criteres"]) else "NON CONFORME"
    r |= {"titre": essai.TITRE, "monde": essai.MONDE, "procedure": essai.__doc__, "verdict": verdict,
          "erreur": erreur, "date": f"{datetime.datetime.now():%Y-%m-%d %H:%M}"}
    (dossier / "resultat.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    rapport.resultat_md(dossier, r)
    return verdict


def filmer(dossier: pathlib.Path) -> None:
    from campagne import video
    essai = charger(dossier)
    r = json.loads((dossier / "resultat.json").read_text(encoding="utf-8"))
    video.rendre(dossier / "trace.npz", dossier / "video.mp4", f"{dossier.name[:3]}  {r['titre']}", r["notes"],
                 r["verdict"], getattr(essai, "ACCELERATION", 1))


def sous_processus(action: str, dossier: pathlib.Path, *args: str) -> tuple[int, str]:
    p = subprocess.run([sys.executable, "-m", "campagne", action, dossier.name, *args], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout.strip() + p.stderr.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Campagne d'essais CANARD")
    parser.add_argument("essais", nargs="*", help="T01, T02… ; tous par défaut")
    parser.add_argument("--jobs", type=int, default=2, help="simulateurs en parallèle")
    parser.add_argument("--sans-video", action="store_true")
    parser.add_argument("--videos-seules", action="store_true", help="refaire les vidéos des essais déjà faits")
    parser.add_argument("--executer", help=argparse.SUPPRESS)
    parser.add_argument("--filmer", help=argparse.SUPPRESS)
    parser.add_argument("--offset", type=int, default=100, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.executer:
        print(executer(HERE / "essais" / args.executer, args.offset))
        return
    if args.filmer:
        filmer(HERE / "essais" / args.filmer)
        return

    tous = sorted(p.parent for p in (HERE / "essais").glob("T*/essai.py"))
    choisis = [d for d in tous if not args.essais or d.name[:3] in args.essais]
    if not choisis:
        sys.exit("aucun essai ne correspond")

    def lancer(dossier: pathlib.Path, rang: int) -> None:
        for tentative in (1, 2):
            debut = time.monotonic()
            _, sortie = sous_processus("--executer", dossier, "--offset", str(100 + 20 * rang))
            verdict = sortie.splitlines()[-1] if sortie else "ERREUR"
            print(f"{dossier.name:42s} {verdict:14s} {time.monotonic() - debut:5.0f} s", flush=True)
            if verdict != "NON VALIDE":
                break

    if not args.videos_seules:
        exclusifs = [d for d in choisis if getattr(charger(d), "EXCLUSIF", False)]
        autres = [d for d in choisis if d not in exclusifs]
        for i, d in enumerate(exclusifs):
            lancer(d, i)
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(lancer, autres, range(len(exclusifs), len(choisis))))
    if not args.sans_video:
        with ThreadPoolExecutor(2) as pool:
            for d, (code, sortie) in zip(choisis, pool.map(lambda d: sous_processus("--filmer", d), choisis)):
                if code:
                    print(f"vidéo de {d.name} impossible :\n{sortie[-800:]}")
    print(rapport.rapport_md(tous))


if __name__ == "__main__":
    main()
