# T07 – Détection d'une dénivellation de 30 mm

**CONFORME** · essai du 2026-12-31 16:21 · monde « banc »

Approche d'un creux de 30 mm à 0,2 m/s sous 12 orientations : il doit être détecté à chaque fois.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| PER-004 | Passages détectés sur 12 | 12 | = 12 | conforme |
| PER-004 | Marge minimale entre roue et bord à l'arrêt | 35,6 mm | ≥ 0 mm | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Creux de 30 mm, robot orienté à 0° |
| 3,0 s | Creux de 30 mm, robot orienté à 30° |
| 5,9 s | Creux de 30 mm, robot orienté à 60° |
| 8,9 s | Creux de 30 mm, robot orienté à 90° |
| 11,9 s | Creux de 30 mm, robot orienté à 120° |
| 14,8 s | Creux de 30 mm, robot orienté à 150° |
| 17,8 s | Creux de 30 mm, robot orienté à 180° |
| 20,8 s | Creux de 30 mm, robot orienté à 210° |
| 23,8 s | Creux de 30 mm, robot orienté à 240° |
| 26,7 s | Creux de 30 mm, robot orienté à 270° |
| 29,7 s | Creux de 30 mm, robot orienté à 300° |
| 32,7 s | Creux de 30 mm, robot orienté à 330° |

## Mesures

```json
{
 "marge_roue_mm": {
  "0": 80.9,
  "30": 74.5,
  "60": 35.6,
  "90": 74.9,
  "120": 81.4,
  "150": 74.4,
  "180": 36.5,
  "210": 75.2,
  "240": 84.6,
  "270": 74.3,
  "300": 36.2,
  "330": 74.7
 }
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,997 sur la pire seconde.
