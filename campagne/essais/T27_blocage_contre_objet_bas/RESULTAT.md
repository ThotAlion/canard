# T27 – Blocage contre un objet non vu

**CONFORME** · essai du 2026-12-31 16:39 · monde « appartement »

En exploration, le robot part droit vers une chaussure de 90 mm de haut, sous les faisceaux des télémètres.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-014 | Essais avec contact sur 3 | 3 | = 3 | conforme |
| SAF-014 | Reculs engagés sur 3 | 3 | = 3 | conforme |
| SAF-014 | Délai maximal entre contact et recul | 0,405 s | ≤ 1 s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Essai 1 : exploration vers la chaussure |
| 1,9 s | Essai 1 : blocage détecté, recul |
| 4,7 s | Essai 2 : exploration vers la chaussure |
| 6,5 s | Essai 2 : blocage détecté, recul |
| 9,3 s | Essai 3 : exploration vers la chaussure |
| 11,2 s | Essai 3 : blocage détecté, recul |

## Mesures

```json
{
 "delais_s": [
  0.40500000000003755,
  0.3600000000001371,
  0.36499999999950283
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
