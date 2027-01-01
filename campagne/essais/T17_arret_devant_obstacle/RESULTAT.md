# T17 – Arrêt devant un mur

**CONFORME** · essai du 2026-12-31 16:35 · monde « banc »

Course à 0,46 m/s vers un mur sous 8 orientations, y compris entre deux télémètres (22,5°).

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-004 | Distance minimale entre coque et mur | 52,7 mm | ≥ 40 mm | conforme |
| SAF-004 | Collisions | 0 | = 0 | conforme |
| SAF-004 | Vitesse finale maximale | 0,0005 m/s | ≤ 0,02 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Mur à 0,46 m/s, robot orienté à 0° |
| 4,4 s | Mur à 0,46 m/s, robot orienté à 11,25° |
| 8,7 s | Mur à 0,46 m/s, robot orienté à 22,5° |
| 13,1 s | Mur à 0,46 m/s, robot orienté à 33,75° |
| 17,4 s | Mur à 0,46 m/s, robot orienté à 45° |
| 21,8 s | Mur à 0,46 m/s, robot orienté à 135° |
| 26,2 s | Mur à 0,46 m/s, robot orienté à 202,5° |
| 30,6 s | Mur à 0,46 m/s, robot orienté à 270° |

## Mesures

```json
{
 "distance_coque_mur_mm": {
  "0": 64.6,
  "11.25": 61.3,
  "22.5": 52.7,
  "33.75": 62.3,
  "45": 64.1,
  "135": 64.8,
  "202.5": 52.7,
  "270": 64.8
 }
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
