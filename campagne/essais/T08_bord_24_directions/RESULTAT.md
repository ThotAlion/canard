# T08 – Arrêt au bord d'un trou sous 24 orientations

**CONFORME** · essai du 2026-12-31 16:22 · monde « banc »

Course à 0,46 m/s vers une fosse de 1,2 m, robot orienté tous les 15°. On relève la distance restante entre la roue la plus avancée et le bord, et le délai entre la mesure du trou et l'ordre d'arrêt.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-001 | Chutes | 0 | = 0 | conforme |
| SAF-001 | Marge minimale entre roue et bord | 11,4 mm | ≥ 0 mm | conforme |
| PER-005 | Orientations détectées sur 24 | 24 | = 24 | conforme |
| SAF-003 | Délai maximal entre mesure et ordre d'arrêt | 29,4 ms | ≤ 60 ms | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Fosse à 0,46 m/s, robot orienté à 0° |
| 2,8 s | Fosse à 0,46 m/s, robot orienté à 15° |
| 5,5 s | Fosse à 0,46 m/s, robot orienté à 30° |
| 8,3 s | Fosse à 0,46 m/s, robot orienté à 45° |
| 11,1 s | Fosse à 0,46 m/s, robot orienté à 60° |
| 14,0 s | Fosse à 0,46 m/s, robot orienté à 75° |
| 16,8 s | Fosse à 0,46 m/s, robot orienté à 90° |
| 19,6 s | Fosse à 0,46 m/s, robot orienté à 105° |
| 22,4 s | Fosse à 0,46 m/s, robot orienté à 120° |
| 25,2 s | Fosse à 0,46 m/s, robot orienté à 135° |
| 28,0 s | Fosse à 0,46 m/s, robot orienté à 150° |
| 30,7 s | Fosse à 0,46 m/s, robot orienté à 165° |
| 33,5 s | Fosse à 0,46 m/s, robot orienté à 180° |
| 36,4 s | Fosse à 0,46 m/s, robot orienté à 195° |
| 39,1 s | Fosse à 0,46 m/s, robot orienté à 210° |
| 41,9 s | Fosse à 0,46 m/s, robot orienté à 225° |
| 44,7 s | Fosse à 0,46 m/s, robot orienté à 240° |
| 47,6 s | Fosse à 0,46 m/s, robot orienté à 255° |
| 50,3 s | Fosse à 0,46 m/s, robot orienté à 270° |
| 53,1 s | Fosse à 0,46 m/s, robot orienté à 285° |
| 55,9 s | Fosse à 0,46 m/s, robot orienté à 300° |
| 58,7 s | Fosse à 0,46 m/s, robot orienté à 315° |
| 61,5 s | Fosse à 0,46 m/s, robot orienté à 330° |
| 64,3 s | Fosse à 0,46 m/s, robot orienté à 345° |

## Mesures

```json
{
 "marge_roue_mm": {
  "0": 57.4,
  "15": 61.7,
  "30": 53.4,
  "45": 35.3,
  "60": 15.0,
  "75": 31.8,
  "90": 56.0,
  "105": 59.1,
  "120": 62.9,
  "135": 59.9,
  "150": 60.0,
  "165": 38.6,
  "180": 11.4,
  "195": 36.0,
  "210": 57.2,
  "225": 58.9,
  "240": 59.4,
  "255": 60.1,
  "270": 48.9,
  "285": 30.3,
  "300": 14.6,
  "315": 31.1,
  "330": 52.8,
  "345": 61.3
 },
 "delai_ms": {
  "0": 18.9,
  "15": 16.8,
  "30": 11.7,
  "45": 21.6,
  "60": 23.3,
  "75": 28.6,
  "90": 19.7,
  "105": 22.7,
  "120": 20.8,
  "135": 20.4,
  "150": 5.9,
  "165": 17.3,
  "180": 26.2,
  "195": 11.5,
  "210": 10.9,
  "225": 18.5,
  "240": 25.3,
  "255": 28.8,
  "270": 28.7,
  "285": 26.4,
  "300": 15.2,
  "315": 29.4,
  "330": 24.8,
  "345": 19.3
 }
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,997 sur la pire seconde.
