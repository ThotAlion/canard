# T11 – Images des deux caméras

**CONFORME** · essai du 2026-12-31 16:23 · monde « appartement »

Débit et format des deux caméras pendant une exploration de 12 s, lus par l'API du robot.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| PER-009 | Débit de la caméra la plus lente | 12,2 images/s | ≥ 10 images/s | conforme |
| PER-009 | Format des images | [(640, 480)] | = [(640, 480)] | conforme |
| IHM-004 | Flux et images fixes disponibles | 2 | = 2 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Lecture des flux MJPEG des deux caméras |

## Mesures

```json
{
 "images_par_s": {
  "left": 12.166666666666666,
  "right": 12.166666666666666
 }
}
```

Facteur temps réel du simulateur : 1 en moyenne, 1 sur la pire seconde.
