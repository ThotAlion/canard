# T33 – Contournement d'une fosse inconnue

**CONFORME** · essai du 2026-12-31 16:40 · monde « banc »

La destination est derrière une fosse de 1,5 x 1,6 m absente de la carte. Le robot doit la découvrir avec ses capteurs de sol, l'inscrire sur la carte, recalculer son trajet et la contourner.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-009 | Destination acceptée (code HTTP) | 200 | = 200 | conforme |
| CTL-012 | État final | arrived | = arrived | conforme |
| CTL-012 | Distance au but | 0,0302 m | ≤ 0,1 m | conforme |
| CTL-012 | Détections de la fosse suivies d'un recul | 10 | ≥ 1 | conforme |
| CTL-012 | Chutes | 0 | = 0 | conforme |
| CTL-012 | Contacts | 0 | = 0 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Destination derrière la fosse |

## Mesures

```json
{
 "etat": "arrived",
 "message": null,
 "duree": 42.425,
 "chemin": 5.872691554806393,
 "rotation": 22.333804789150392,
 "ecart_cap_max": 90.17785156766374,
 "vitesse_max": 0.4566614071120024,
 "reculs": 10,
 "contacts": 0
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,997 sur la pire seconde.
