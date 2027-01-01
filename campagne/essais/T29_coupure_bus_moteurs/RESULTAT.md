# T29 – Coupure du bus des moteurs

**CONFORME** · essai du 2026-12-31 16:39 · monde « banc »

Le bus Dynamixel est débranché pendant la marche, moteurs toujours alimentés : le chien de garde de bus des XL-330 doit les arrêter.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-015 | Délai maximal d'arrêt des moteurs | 105 ms | ≤ 150 ms | conforme |
| SAF-015 | Vitesse 1 s après la coupure | 0,0001 m/s | ≤ 0,01 m/s | conforme |
| SAF-015 | Défaut signalé par le robot | moteur muet | = moteur muet | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Essai 1 : marche à 0,46 m/s |
| 1,8 s | Essai 1 : bus moteurs débranché |
| 3,9 s | Essai 2 : marche à 0,46 m/s |
| 5,7 s | Essai 2 : bus moteurs débranché |
| 7,8 s | Essai 3 : marche à 0,46 m/s |
| 9,7 s | Essai 3 : bus moteurs débranché |

## Mesures

```json
{
 "delais_ms": [
  104.99999999994891,
  104.99999999986542,
  90.00000000036223
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 1 sur la pire seconde.
