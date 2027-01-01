# T09 – Mouvements autorisés devant un trou

**CONFORME** · essai du 2026-12-31 17:10 · monde « banc »

Robot arrêté face à la fosse : translations tentées dans 12 directions, puis rotation. Deux capteurs de sol voient la fosse, à 30° de part et d'autre : seul un recul à 120° ou plus des deux doit être accepté.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-002 | Directions mal traitées sur 12 | 0 | = 0 | conforme |
| SAF-002 | Rotation résiduelle | 0,0191 ° | ≤ 2 ° | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Direction 0° par rapport au trou : refus attendu |
| 1,5 s | Direction 30° par rapport au trou : refus attendu |
| 3,0 s | Direction 60° par rapport au trou : refus attendu |
| 4,5 s | Direction 90° par rapport au trou : refus attendu |
| 6,0 s | Direction 120° par rapport au trou : refus attendu |
| 7,5 s | Direction 150° par rapport au trou : recul attendu |
| 9,0 s | Direction 180° par rapport au trou : recul attendu |
| 10,5 s | Direction 210° par rapport au trou : recul attendu |
| 12,0 s | Direction 240° par rapport au trou : refus attendu |
| 13,4 s | Direction 270° par rapport au trou : refus attendu |
| 14,9 s | Direction 300° par rapport au trou : refus attendu |
| 16,4 s | Direction 330° par rapport au trou : refus attendu |
| 17,9 s | Rotation : refus attendu |

## Mesures

```json
{
 "deplacement_mm": {
  "0": 0.0,
  "30": 0.0,
  "60": 0.0,
  "90": 0.0,
  "120": 0.0,
  "150": 105.1,
  "180": 109.8,
  "210": 106.5,
  "240": 0.8,
  "270": 0.5,
  "300": 0.3,
  "330": 0.2
 },
 "rotation_deg": 0.019120243946004745
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,995 sur la pire seconde.
