# T21 – Blocage puis arrêt brutal du programme du Pi

**CONFORME** · essai du 2026-12-31 16:12 · monde « appartement »

En pleine marche, le programme du Raspberry Pi est figé, puis tué : la carte capteurs doit couper les moteurs.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-008 | Vitesse avant l'incident (programme figé) | 0,202 m/s | ≥ 0,1 m/s | conforme |
| SAF-009 | Délai de coupure (programme figé) | 260 ms | ≤ 300 ms | conforme |
| SAF-008 | Vitesse finale (programme figé) | 0 m/s | ≤ 0,01 m/s | conforme |
| SAF-008 | Vitesse avant l'incident (programme tué) | 0,2 m/s | ≥ 0,1 m/s | conforme |
| SAF-008 | Délai de coupure (programme tué) | 255 ms | ≤ 300 ms | conforme |
| SAF-008 | Vitesse finale (programme tué) | 0 m/s | ≤ 0,01 m/s | conforme |
| CTL-002 | Mode après relance | idle | = idle | conforme |
| INT-006 | MOTOR_EN après relance | non | = non | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Exploration |
| 2,0 s | Raspberry Pi : programme figé |
| 4,1 s | Exploration |
| 6,1 s | Raspberry Pi : programme tué |
| 7,1 s | Relance automatique du programme |

## Mesures

```json
{
 "delais_ms": {
  "suspend": 259.99999999999443,
  "kill": 254.99999999999457
 }
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
