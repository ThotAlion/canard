# T01 – Translation dans 8 directions sans changer de cap

**CONFORME** · essai du 2026-12-31 16:18 · monde « banc »

Le robot, cap fixe, parcourt 1 m à 0,2 m/s dans 8 directions depuis le centre du banc.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| MOB-002 | Écart de cap maximal | 0,942 ° | ≤ 10 ° | conforme |
| MOB-002 | Écart latéral maximal | 17,2 mm | ≤ 100 mm | conforme |
| CTL-003 | Erreur de vitesse maximale en régime établi | 0,313 % | ≤ 15 % | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Direction 0° : 1 m à 0,2 m/s |
| 6,2 s | Direction 45° : 1 m à 0,2 m/s |
| 12,3 s | Direction 90° : 1 m à 0,2 m/s |
| 18,5 s | Direction 135° : 1 m à 0,2 m/s |
| 24,7 s | Direction 180° : 1 m à 0,2 m/s |
| 30,8 s | Direction 225° : 1 m à 0,2 m/s |
| 37,0 s | Direction 270° : 1 m à 0,2 m/s |
| 43,2 s | Direction 315° : 1 m à 0,2 m/s |

## Mesures

```json
{
 "ecart_lateral_mm": [
  0.09414884479719277,
  6.367882849817819,
  16.97101774271197,
  15.954073386235223,
  3.124119576901269,
  10.741921023209922,
  12.96472938343537,
  17.15698452441505
 ],
 "ecart_cap_deg": [
  0.0008348863654160455,
  0.4398056462928491,
  0.9414745622721141,
  0.7831083879333504,
  0.17553055395148218,
  0.5166631842012689,
  0.8083207739129449,
  0.8125100159526717
 ],
 "erreur_vitesse_pct": [
  0.17781587082849049,
  0.3133120133116396,
  0.2911508424422449,
  0.2988578088965743,
  0.18234382128258508,
  0.27557607482710245,
  0.2787629079759879,
  0.30967454149198603
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,991 sur la pire seconde.
