# T18 – Panne d'un télémètre de couronne

**CONFORME** · essai du 2026-12-31 17:10 · monde « banc »

Le télémètre avant est en panne : la vitesse vers l'avant est limitée, pas vers l'arrière.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-005 | Vitesse maximale vers le secteur en panne | 0,101 m/s | ≤ 0,105 m/s | conforme |
| SAF-005 | Vitesse dans l'autre sens (0,40 m/s au plus hors marche avant) | 0,4 m/s | ≥ 0,38 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Marche avant à 0,46 m/s |
| 2,0 s | Télémètre avant en panne : 0,10 m/s au plus |
| 5,1 s | Marche arrière : vitesse normale |

## Mesures

```json
{
 "vitesse_normale": 0.4584548377942097
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,998 sur la pire seconde.
