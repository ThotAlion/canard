# T22 – Arrêt d'urgence et réarmement

**CONFORME** · essai du 2026-12-31 16:36 · monde « banc »

Arrêt d'urgence pendant la marche, tentatives de reprise, puis réarmement.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-010 | Délai de coupure des moteurs | 15 ms | ≤ 100 ms | conforme |
| SAF-010 | Codes HTTP des commandes verrouillées | [409] | = [409] | conforme |
| SAF-010 | Vitesse sous arrêt d'urgence | 0 m/s | ≤ 0,01 m/s | conforme |
| SAF-010 | Moteurs alimentés par le seul réarmement | non | = non | conforme |
| SAF-010 | Vitesse après réarmement | 0,201 m/s | ≥ 0,17 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Marche à 0,46 m/s |
| 2,0 s | Arrêt d'urgence |
| 3,0 s | Commandes refusées tant que l'arrêt est verrouillé |
| 5,0 s | Réarmé : la marche reprend |

## Mesures

```json
{}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
