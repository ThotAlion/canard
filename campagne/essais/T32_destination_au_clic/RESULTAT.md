# T32 – Destination donnée par un clic sur la carte

**CONFORME** · essai du 2026-12-31 16:17 · monde « appartement »

Un vrai navigateur clique cinq fois sur la carte de la page. Le robot doit rejoindre chaque point, d'une pièce à l'autre, tête en avant et au plus vite. Temps idéal : plus court chemin à 0,46 m/s et rotation initiale à 4,4 rad/s.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| IHM-009 | Clics suivis d'une arrivée, sur 5 | 5 | = 5 | conforme |
| CTL-009 | Distance maximale entre le robot arrêté et le point cliqué | 0,069 m | ≤ 0,1 m | conforme |
| CTL-009 | Contacts et chutes | 0 | = 0 | conforme |
| CTL-010 | Écart maximal entre le cap et la vitesse | 6,62 ° | ≤ 10 ° | conforme |
| CTL-011 | Vitesse maximale la plus faible des 5 trajets | 0,458 m/s | ≥ 0,4 m/s | conforme |
| CTL-011 | Durée totale rapportée au temps idéal | 1,19 | ≤ 1,25 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Clic 1 sur la carte |
| 6,0 s | Clic 2 sur la carte |
| 11,4 s | Clic 3 sur la carte |
| 16,1 s | Clic 4 sur la carte |
| 23,9 s | Clic 5 sur la carte |

## Mesures

```json
{
 "trajets": [
  {
   "etat": "arrived",
   "message": null,
   "duree": 4.345000000000001,
   "chemin": 1.780146690184867,
   "rotation": 0.8478319392003497,
   "ecart_cap_max": 5.384845261166763,
   "vitesse_max": 0.4583570872413341,
   "reculs": 0,
   "contacts": 0,
   "but": [
    4.3,
    3.1
   ],
   "erreur_m": 0.013711597562056388,
   "temps_ideal_s": 3.9130671474366294,
   "duree_s": 4.78,
   "chute": false
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 4.065000000000001,
   "chemin": 1.6683432380956071,
   "rotation": 0.5539694773571759,
   "ecart_cap_max": 6.616731263627929,
   "vitesse_max": 0.46151614217872905,
   "reculs": 0,
   "contacts": 0,
   "but": [
    6.0,
    3.1
   ],
   "erreur_m": 0.02950529414772811,
   "temps_ideal_s": 3.6785730494003968,
   "duree_s": 4.175,
   "chute": false
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 3.3750000000000018,
   "chemin": 1.023783616111331,
   "rotation": 2.3947495770850478,
   "ecart_cap_max": 2.6824815101600548,
   "vitesse_max": 0.4584521765360083,
   "reculs": 0,
   "contacts": 0,
   "but": [
    6.0,
    4.15
   ],
   "erreur_m": 0.04261811983894898,
   "temps_ideal_s": 2.792819752378727,
   "duree_s": 3.455000000000001,
   "chute": false
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 3.9350000000000023,
   "chemin": 1.6324856452302094,
   "rotation": 1.2141446834961727,
   "ecart_cap_max": 1.3011431571762044,
   "vitesse_max": 0.46065281236289946,
   "reculs": 0,
   "contacts": 0,
   "but": [
    7.5,
    3.1
   ],
   "erreur_m": 0.06898904856161259,
   "temps_ideal_s": 4.752997944028733,
   "duree_s": 6.615000000000003,
   "chute": false
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 8.945000000000004,
   "chemin": 3.477495460135973,
   "rotation": 3.3158936212540917,
   "ecart_cap_max": 3.4137813374486132,
   "vitesse_max": 0.46072188167047584,
   "reculs": 0,
   "contacts": 0,
   "but": [
    4.0,
    3.1
   ],
   "erreur_m": 0.043902270696326795,
   "temps_ideal_s": 8.407372768904215,
   "duree_s": 9.030000000000001,
   "chute": false
  }
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,996 sur la pire seconde.
