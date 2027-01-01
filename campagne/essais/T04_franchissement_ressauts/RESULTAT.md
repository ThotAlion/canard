# T04 – Franchissement de ressauts sans fausse alerte

**CONFORME** · essai du 2026-12-31 17:10 · monde « banc »

Montée sur une plaque de 3 mm à 0,2 m/s sous 8 orientations, puis passage sur une plaque de 10 mm : les capteurs de sol ne doivent signaler aucun trou.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| MOB-007 | Orientations franchies sur 8 | 8 | = 8 | conforme |
| PER-008 | Fausses détections de trou | 0 | = 0 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Ressaut de 3 mm, robot orienté à 0° |
| 4,1 s | Ressaut de 3 mm, robot orienté à 45° |
| 7,9 s | Ressaut de 3 mm, robot orienté à 90° |
| 11,7 s | Ressaut de 3 mm, robot orienté à 135° |
| 15,5 s | Ressaut de 3 mm, robot orienté à 180° |
| 19,3 s | Ressaut de 3 mm, robot orienté à 225° |
| 23,2 s | Ressaut de 3 mm, robot orienté à 270° |
| 27,0 s | Ressaut de 3 mm, robot orienté à 315° |
| 31,4 s | Descente d'une plaque de 10 mm |
| 36,5 s | Approche de la plaque de 10 mm |

## Mesures

```json
{
 "franchis": 8,
 "alertes": 0
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,986 sur la pire seconde.
