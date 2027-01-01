# T23 – Surchauffe et surcharge d'un moteur

**CONFORME** · essai du 2026-12-31 16:36 · monde « banc »

Surchauffe simulée d'un moteur (65 °C), puis surcharge signalée par un autre, pendant la marche.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-011 | Moteur 2 à 65 °C : défaut signalé | surchauffe moteur | = surchauffe moteur | conforme |
| SAF-011 | Moteur 2 à 65 °C : moteurs alimentés | non | = non | conforme |
| SAF-011 | Moteur 2 à 65 °C : vitesse | 0 m/s | ≤ 0,01 m/s | conforme |
| SAF-011 | Moteur 1 en surcharge : défaut signalé | défaut matériel moteur | = défaut matériel moteur | conforme |
| SAF-011 | Moteur 1 en surcharge : moteurs alimentés | non | = non | conforme |
| SAF-011 | Moteur 1 en surcharge : vitesse | 0,0001 m/s | ≤ 0,01 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Marche à 0,2 m/s |
| 1,6 s | Moteur 2 à 65 °C |
| 3,3 s | Marche à 0,2 m/s |
| 4,8 s | Moteur 1 en surcharge |

## Mesures

```json
{}
```

Facteur temps réel du simulateur : 0,999 en moyenne, 0,997 sur la pire seconde.
