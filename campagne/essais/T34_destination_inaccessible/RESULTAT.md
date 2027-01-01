# T34 – Destination inaccessible et annulation

**CONFORME** · essai du 2026-12-31 16:41 · monde « banc »

Destination de l'autre côté d'un mur : le robot doit finir par renoncer en le disant, sans choc. Puis un trajet normal est interrompu par le bouton Repos et un autre par l'arrêt d'urgence.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-012 | État final | failed | = failed | conforme |
| CTL-012 | Raison donnée à l'opérateur | oui | = oui | conforme |
| CTL-012 | Contacts | 0 | = 0 | conforme |
| CTL-012 | Vitesse après abandon | 0,0007 m/s | ≤ 0,01 m/s | conforme |
| CTL-012 | Vitesse 1 s après « Repos » | 0,0001 m/s | ≤ 0,01 m/s | conforme |
| CTL-012 | Trajet oublié après « Repos » | idle | = idle | conforme |
| CTL-012 | Vitesse 1 s après « Arrêt d'urgence » | 0 m/s | ≤ 0,01 m/s | conforme |
| CTL-012 | Trajet oublié après « Arrêt d'urgence » | idle | = idle | conforme |
| SAF-010 | Destination refusée sous arrêt d'urgence (code HTTP) | 409 | = 409 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Destination derrière le mur |
| 35,1 s | Trajet interrompu : Repos |
| 36,6 s | Trajet interrompu : Arrêt d'urgence |

## Mesures

```json
{
 "etat": "failed",
 "message": "aucun passage trouvé, trajet abandonné",
 "duree": 33.81,
 "chemin": 12.300164781622849,
 "rotation": 18.32787397595784,
 "ecart_cap_max": 4.195122829943956,
 "vitesse_max": 0.46084374261351796,
 "reculs": 0,
 "contacts": 0
}
```

Facteur temps réel du simulateur : 0,997 en moyenne, 0,937 sur la pire seconde.
