# T25 – Batterie informatique faible puis vide

**CONFORME** · essai du 2026-12-31 16:37 · monde « appartement »

La batterie informatique devient faible, puis vide, pendant une exploration. La commande d'extinction du système est vérifiée par test unitaire.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| ENE-005 | Erreur de tension | 0 % | ≤ 2 % | conforme |
| ENE-006 | Alerte de batterie faible | oui | = oui | conforme |
| ENE-006 | Mode conservé sous alerte | explore | = explore | conforme |
| ENE-007 | Délai avant arrêt | 2,03 s | ≤ 3 s | conforme |
| ENE-007 | Vitesse finale | 0 m/s | ≤ 0,01 m/s | conforme |
| ENE-007 | Remise en marche refusée (code HTTP) | 409 | = 409 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Exploration, batterie informatique pleine |
| 2,0 s | Batterie informatique faible : alerte attendue |
| 4,0 s | Batterie informatique vide : arrêt attendu |

## Mesures

```json
{
 "defaut": "batterie vide : informatique"
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
