# T13 – Démarrage au repos et changements de mode

**CONFORME** · essai du 2026-12-31 16:23 · monde « appartement »

Après démarrage, le robot reste au repos moteurs coupés et refuse les consignes ; puis passage par chaque mode.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-002 | Mode au démarrage | idle | = idle | conforme |
| CTL-002 | Moteurs alimentés au démarrage | non | = non | conforme |
| CTL-002 | Déplacement au démarrage | 0,0145 mm | ≤ 1 mm | conforme |
| CTL-002 | Consigne au repos (code HTTP) | 409 | = 409 | conforme |
| CTL-001 | Déplacement en teleop | 0,365 m | ≥ 0,2 m | conforme |
| CTL-001 | Passage direct en explore | explore | = explore | conforme |
| CTL-001 | Moteurs alimentés de retour en idle | non | = non | conforme |
| CTL-001 | Mode inconnu refusé (code HTTP) | 400 | = 400 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Après démarrage : repos attendu |
| 4,4 s | Mode teleop |
| 6,4 s | Mode explore |
| 9,5 s | Retour au mode idle : moteurs coupés |

## Mesures

```json
{}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
