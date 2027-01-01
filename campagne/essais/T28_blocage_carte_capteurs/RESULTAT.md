# T28 – Blocage du programme de la carte capteurs

**CONFORME** · essai du 2026-12-31 16:12 · monde « banc »

Le programme du RP2040 est figé pendant la marche : le Pi doit s'arrêter, puis le chien de garde matériel redémarre la carte.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-013 | Vitesse pendant le blocage | 0,0006 m/s | ≤ 0,01 m/s | conforme |
| SAF-013 | Délai de redémarrage | 0,8 s | ≤ 1 s | conforme |
| SAF-013 | Délai de rétablissement complet | 1,21 s | ≤ 3 s | conforme |
| SAF-013 | Vitesse après reprise | 0,201 m/s | ≥ 0,17 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Marche à 0,2 m/s |
| 2,0 s | Programme du RP2040 figé |
| 2,8 s | Redémarrage par le chien de garde |
| 3,2 s | Mesures rétablies : l'opérateur relance la marche |

## Mesures

```json
{}
```

Facteur temps réel du simulateur : 1 en moyenne, 1 sur la pire seconde.
