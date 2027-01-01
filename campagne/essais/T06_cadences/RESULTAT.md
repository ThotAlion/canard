# T06 – Cadences des capteurs, de l'UART et de la commande

**CONFORME** · essai du 2026-12-31 16:11 · monde « appartement »

40 s d'exploration : cadence des trames UART, âge des mesures à l'émission, période de la boucle de commande et facteur temps réel.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| PER-003 | Âge maximal d'une mesure de couronne | 47,4 ms | ≤ 60 ms | conforme |
| PER-006 | Âge maximal d'une mesure de sol | 15,8 ms | ≤ 25 ms | conforme |
| INT-004 | Cadence des trames, minimum | 50 Hz | ≥ 47,5 Hz | conforme |
| INT-004 | Cadence des trames, maximum | 50 Hz | ≤ 52,5 Hz | conforme |
| CTL-005 | Écart de la période moyenne à 20 ms | 0,0022 ms | ≤ 1 ms | conforme |
| CTL-005 | 99e centile de la période, au pire | 20,6 ms | ≤ 30 ms | conforme |
| SIM-007 | Facteur temps réel moyen | 1 | ≥ 0,95 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Exploration, relevé des cadences |

## Mesures

```json
{
 "age_max_ms": [
  32.47311510536019,
  33.66683004314473,
  33.121546112430224,
  47.41895934925742,
  33.786958307049645,
  32.626555411603476,
  33.32059202104938,
  33.43276451021666,
  15.832062500001484,
  15.801142499999514,
  15.763726500000303,
  15.726310500000181,
  15.689142499999434,
  15.804198499999984
 ],
 "trames_par_s": 50.03108292925525,
 "boucle_max_ms": 48.770499881356955,
 "trames_perdues": 0,
 "erreurs_crc": 0
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,997 sur la pire seconde.
