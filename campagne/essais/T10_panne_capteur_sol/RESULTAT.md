# T10 – Panne d'un capteur de sol en marche

**CONFORME** · essai du 2026-12-31 16:22 · monde « banc »

Un des deux capteurs de sol avant cesse de répondre pendant la marche : la panne doit être traitée comme un trou.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| PER-007 | Panne signalée comme un trou | oui | = oui | conforme |
| PER-007 | Vitesse après la panne | 0,0005 m/s | ≤ 0,01 m/s | conforme |
| PER-007 | Vitesse après rétablissement | 0,201 m/s | ≥ 0,17 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Marche normale à 0,2 m/s |
| 2,0 s | Capteur de sol avant gauche en panne |
| 3,6 s | Capteur rétabli : la marche reprend |

## Mesures

```json
{
 "delai_arret_ms": 30
}
```

Facteur temps réel du simulateur : 1 en moyenne, 1 sur la pire seconde.
