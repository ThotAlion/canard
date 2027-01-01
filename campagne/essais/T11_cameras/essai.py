"""Débit et format des deux caméras pendant une exploration de 12 s, lus par l'API du robot."""
import io
import time
import urllib.request

from PIL import Image

from campagne.banc import Banc

TITRE = "Images des deux caméras"
MONDE = "appartement"


def run(b: Banc) -> None:
    b.mode("explore")
    b.note("Lecture des flux MJPEG des deux caméras")
    debits, formats = {}, set()
    for nom in ("left", "right"):
        with urllib.request.urlopen(f"{b.url}/camera/{nom}/stream", timeout=3) as flux:
            n, debut = 0, None
            while debut is None or time.monotonic() - debut < 6:
                n += flux.read1(65536).count(b"--frame")
                debut = debut or time.monotonic()
        debits[nom] = (n - 1) / 6
        code, jpeg = b.robot.request("GET", f"/camera/{nom}/snapshot.jpg")
        (b.dossier / f"camera_{nom}.jpg").write_bytes(jpeg)
        formats.add(Image.open(io.BytesIO(jpeg)).size if code == 200 else code)
        b.etat()
    b.mesures = {"images_par_s": debits}
    b.verifier("PER-009", "Débit de la caméra la plus lente", min(debits.values()), ">=", 10, "images/s")
    b.verifier("PER-009", "Format des images", str(sorted(formats)), "==", "[(640, 480)]")
    b.verifier("IHM-004", "Flux et images fixes disponibles", len(debits), "==", 2)
