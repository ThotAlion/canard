# T19 – Arrêt sans nouvelle consigne

**CONFORME** · essai du 2026-12-31 16:35 · monde « banc »

L'opérateur cesse d'émettre pendant la marche à 0,46 m/s.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-006 | Délai maximal jusqu'à l'immobilité | 0,675 s | ≤ 0,7 s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Essai 1 : marche à 0,46 m/s |
| 1,9 s | Essai 1 : plus aucune consigne |
| 3,1 s | Essai 2 : marche à 0,46 m/s |
| 5,0 s | Essai 2 : plus aucune consigne |
| 6,2 s | Essai 3 : marche à 0,46 m/s |
| 8,1 s | Essai 3 : plus aucune consigne |
| 9,3 s | Essai 4 : marche à 0,46 m/s |
| 11,2 s | Essai 4 : plus aucune consigne |
| 12,5 s | Essai 5 : marche à 0,46 m/s |
| 14,3 s | Essai 5 : plus aucune consigne |

## Mesures

```json
{
 "delais_s": [
  0.6550000000000002,
  0.6499999999999995,
  0.6750000000000007,
  0.6500000000000004,
  0.6449999999999996
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
