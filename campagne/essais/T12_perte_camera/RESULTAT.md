# T12 – Perte et retour d'une caméra en marche

**CONFORME** · essai du 2026-12-31 16:23 · monde « appartement »

La caméra gauche est débranchée puis rebranchée pendant une exploration.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| PER-010 | Caméra droite toujours en ligne | oui | = oui | conforme |
| PER-010 | Mode conservé | explore | = explore | conforme |
| PER-010 | Distance parcourue sans la caméra | 1,03 m | ≥ 0,2 m | conforme |
| PER-010 | Délai de reprise | 0,919 s | ≤ 5 s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Exploration avec les deux caméras |
| 2,0 s | Caméra gauche débranchée |
| 7,2 s | Caméra gauche rebranchée |

## Mesures

```json
{
 "chemin_sans_camera_m": 1.0327162305579327,
 "delai_retour_s": 0.9190297001041472
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
