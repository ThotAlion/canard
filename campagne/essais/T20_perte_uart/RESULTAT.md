# T20 – Coupure de l'UART en marche

**CONFORME** · essai du 2026-12-31 16:36 · monde « banc »

La liaison entre le Raspberry Pi et la carte capteurs est débranchée pendant la marche.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-007 | Délai maximal d'arrêt | 210 ms | ≤ 300 ms | conforme |
| SAF-007 | Vitesse 1,2 s après la coupure | 0 m/s | ≤ 0,01 m/s | conforme |
| SAF-008 | Moteurs alimentés sans battement de cœur | non | = non | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Essai 1 : marche à 0,46 m/s |
| 1,8 s | Essai 1 : UART débranché |
| 3,1 s | Essai 1 : UART rebranché |
| 4,3 s | Essai 2 : marche à 0,46 m/s |
| 6,1 s | Essai 2 : UART débranché |
| 7,4 s | Essai 2 : UART rebranché |
| 8,6 s | Essai 3 : marche à 0,46 m/s |
| 10,4 s | Essai 3 : UART débranché |
| 11,7 s | Essai 3 : UART rebranché |

## Mesures

```json
{
 "delais_ms": [
  209.99999999995066,
  199.99999999985897,
  210.00000000047336
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 1 sur la pire seconde.
