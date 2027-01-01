# T03 – Vitesse de translation maximale

**CONFORME** · essai du 2026-12-31 16:19 · monde « banc »

Consigne de 0,46 m/s, maximum des moteurs, dans 8 directions ; la vitesse vraie est relevée en régime établi.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| INT-005 | XL-330 répondant en Dynamixel 2.0 | 3 | = 3 | conforme |
| MOB-004 | Vitesse établie en marche avant | 0,459 m/s | ≥ 0,44 m/s | conforme |
| MOB-004 | Vitesse établie la plus faible des 8 directions | 0,399 m/s | ≥ 0,38 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Direction 0° : vitesse maximale |
| 3,6 s | Direction 45° : vitesse maximale |
| 7,1 s | Direction 90° : vitesse maximale |
| 10,7 s | Direction 135° : vitesse maximale |
| 14,3 s | Direction 180° : vitesse maximale |
| 18,0 s | Direction 225° : vitesse maximale |
| 21,5 s | Direction 270° : vitesse maximale |
| 25,1 s | Direction 315° : vitesse maximale |

## Mesures

```json
{
 "vitesse_m_s": {
  "0": 0.45928647481341106,
  "45": 0.41384542176060335,
  "90": 0.3995393426573572,
  "135": 0.3999894409041825,
  "180": 0.4000413945914644,
  "225": 0.3992369671399746,
  "270": 0.3996461029166632,
  "315": 0.40000290908813635
 }
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
