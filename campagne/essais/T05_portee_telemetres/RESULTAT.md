# T05 – Portée et précision des télémètres

**CONFORME** · essai du 2026-12-31 16:20 · monde « banc »

Face au mur, comparaison des distances mesurées et vraies : 9 distances jusqu'à 4,2 m pour le faisceau avant, puis les 24 faisceaux à 4 m.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| PER-001 | Faisceaux présents dans la télémétrie | 24 | = 24 | conforme |
| PER-002 | Pire erreur, en part de la tolérance | 0,285 | ≤ 1 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Faisceau 1 à 50 mm du mur |
| 0,9 s | Faisceau 1 à 100 mm du mur |
| 1,8 s | Faisceau 1 à 250 mm du mur |
| 2,7 s | Faisceau 1 à 500 mm du mur |
| 3,5 s | Faisceau 1 à 1000 mm du mur |
| 4,4 s | Faisceau 1 à 2000 mm du mur |
| 5,3 s | Faisceau 1 à 3000 mm du mur |
| 6,2 s | Faisceau 1 à 4000 mm du mur |
| 7,1 s | Faisceau 1 à 4200 mm du mur |
| 8,0 s | Faisceau 0 à 4000 mm du mur |
| 8,9 s | Faisceau 1 à 4000 mm du mur |
| 9,8 s | Faisceau 2 à 4000 mm du mur |
| 10,6 s | Faisceau 3 à 4000 mm du mur |
| 11,5 s | Faisceau 4 à 4000 mm du mur |
| 12,4 s | Faisceau 5 à 4000 mm du mur |
| 13,3 s | Faisceau 6 à 4000 mm du mur |
| 14,2 s | Faisceau 7 à 4000 mm du mur |
| 15,1 s | Faisceau 8 à 4000 mm du mur |
| 16,0 s | Faisceau 9 à 4000 mm du mur |
| 16,8 s | Faisceau 10 à 4000 mm du mur |
| 17,7 s | Faisceau 11 à 4000 mm du mur |
| 18,6 s | Faisceau 12 à 4000 mm du mur |
| 19,5 s | Faisceau 13 à 4000 mm du mur |
| 20,4 s | Faisceau 14 à 4000 mm du mur |
| 21,3 s | Faisceau 15 à 4000 mm du mur |
| 22,2 s | Faisceau 16 à 4000 mm du mur |
| 23,1 s | Faisceau 17 à 4000 mm du mur |
| 23,9 s | Faisceau 18 à 4000 mm du mur |
| 24,8 s | Faisceau 19 à 4000 mm du mur |
| 25,7 s | Faisceau 20 à 4000 mm du mur |
| 26,6 s | Faisceau 21 à 4000 mm du mur |
| 27,5 s | Faisceau 22 à 4000 mm du mur |
| 28,4 s | Faisceau 23 à 4000 mm du mur |

## Mesures

```json
{
 "points": [
  {
   "faisceau": 1,
   "vraie_mm": 50,
   "erreur_mm": 4.0,
   "part_tolerance": 0.134
  },
  {
   "faisceau": 1,
   "vraie_mm": 100,
   "erreur_mm": 2.0,
   "part_tolerance": 0.067
  },
  {
   "faisceau": 1,
   "vraie_mm": 250,
   "erreur_mm": 2.0,
   "part_tolerance": 0.067
  },
  {
   "faisceau": 1,
   "vraie_mm": 500,
   "erreur_mm": 8.0,
   "part_tolerance": 0.267
  },
  {
   "faisceau": 1,
   "vraie_mm": 1000,
   "erreur_mm": 13.0,
   "part_tolerance": 0.26
  },
  {
   "faisceau": 1,
   "vraie_mm": 2000,
   "erreur_mm": 23.0,
   "part_tolerance": 0.23
  },
  {
   "faisceau": 1,
   "vraie_mm": 3000,
   "erreur_mm": 40.0,
   "part_tolerance": 0.267
  },
  {
   "faisceau": 1,
   "vraie_mm": 4000,
   "erreur_mm": 38.0,
   "part_tolerance": 0.19
  },
  {
   "faisceau": 1,
   "vraie_mm": 4200,
   "erreur_mm": 48.0,
   "part_tolerance": 0.229
  },
  {
   "faisceau": 0,
   "vraie_mm": 4000,
   "erreur_mm": 44.0,
   "part_tolerance": 0.22
  },
  {
   "faisceau": 1,
   "vraie_mm": 4000,
   "erreur_mm": 52.0,
   "part_tolerance": 0.26
  },
  {
   "faisceau": 2,
   "vraie_mm": 4000,
   "erreur_mm": 51.0,
   "part_tolerance": 0.255
  },
  {
   "faisceau": 3,
   "vraie_mm": 4000,
   "erreur_mm": 49.0,
   "part_tolerance": 0.245
  },
  {
   "faisceau": 4,
   "vraie_mm": 4000,
   "erreur_mm": 41.0,
   "part_tolerance": 0.205
  },
  {
   "faisceau": 5,
   "vraie_mm": 4000,
   "erreur_mm": 46.0,
   "part_tolerance": 0.23
  },
  {
   "faisceau": 6,
   "vraie_mm": 4000,
   "erreur_mm": 51.0,
   "part_tolerance": 0.255
  },
  {
   "faisceau": 7,
   "vraie_mm": 4000,
   "erreur_mm": 39.0,
   "part_tolerance": 0.195
  },
  {
   "faisceau": 8,
   "vraie_mm": 4000,
   "erreur_mm": 56.0,
   "part_tolerance": 0.28
  },
  {
   "faisceau": 9,
   "vraie_mm": 4000,
   "erreur_mm": 42.0,
   "part_tolerance": 0.21
  },
  {
   "faisceau": 10,
   "vraie_mm": 4000,
   "erreur_mm": 53.0,
   "part_tolerance": 0.265
  },
  {
   "faisceau": 11,
   "vraie_mm": 4000,
   "erreur_mm": 39.0,
   "part_tolerance": 0.195
  },
  {
   "faisceau": 12,
   "vraie_mm": 4000,
   "erreur_mm": 36.0,
   "part_tolerance": 0.18
  },
  {
   "faisceau": 13,
   "vraie_mm": 4000,
   "erreur_mm": 44.0,
   "part_tolerance": 0.22
  },
  {
   "faisceau": 14,
   "vraie_mm": 4000,
   "erreur_mm": 47.0,
   "part_tolerance": 0.235
  },
  {
   "faisceau": 15,
   "vraie_mm": 4000,
   "erreur_mm": 46.0,
   "part_tolerance": 0.23
  },
  {
   "faisceau": 16,
   "vraie_mm": 4000,
   "erreur_mm": 45.0,
   "part_tolerance": 0.225
  },
  {
   "faisceau": 17,
   "vraie_mm": 4000,
   "erreur_mm": 44.0,
   "part_tolerance": 0.22
  },
  {
   "faisceau": 18,
   "vraie_mm": 4000,
   "erreur_mm": 57.0,
   "part_tolerance": 0.285
  },
  {
   "faisceau": 19,
   "vraie_mm": 4000,
   "erreur_mm": 48.0,
   "part_tolerance": 0.24
  },
  {
   "faisceau": 20,
   "vraie_mm": 4000,
   "erreur_mm": 38.0,
   "part_tolerance": 0.19
  },
  {
   "faisceau": 21,
   "vraie_mm": 4000,
   "erreur_mm": 43.0,
   "part_tolerance": 0.215
  },
  {
   "faisceau": 22,
   "vraie_mm": 4000,
   "erreur_mm": 31.0,
   "part_tolerance": 0.155
  },
  {
   "faisceau": 23,
   "vraie_mm": 4000,
   "erreur_mm": 44.0,
   "part_tolerance": 0.22
  }
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,998 sur la pire seconde.
