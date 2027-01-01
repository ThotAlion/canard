# T37 – Trajets dès le démarrage, sans faux obstacle

**CONFORME** · essai du 2026-12-31 16:49 · monde « appartement »

Destinations données dès la mise en route, sur une carte vide. Le robot ne doit ni croire à un choc quand il accélère, ni inscrire sur sa carte des obstacles qui n'existent pas et lui barreraient le passage.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-009 | Destinations atteintes sur 7 | 7 | = 7 | conforme |
| SAF-014 | Faux chocs suivis d'un recul | 0 | = 0 | conforme |
| CTL-008 | Cases « obstacle » à plus de 0,25 m de tout obstacle réel | 0 | = 0 | conforme |
| CTL-014 | Erreur de cap maximale à l'arrivée | 0,868 ° | ≤ 3 ° | conforme |
| CTL-009 | Contacts | 0 | = 0 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Destination 1 sur 7 |
| 5,5 s | Destination 2 sur 7 |
| 11,0 s | Destination 3 sur 7 |
| 14,4 s | Destination 4 sur 7 |
| 23,0 s | Destination 5 sur 7 |
| 27,4 s | Destination 6 sur 7 |
| 33,5 s | Destination 7 sur 7 |

## Mesures

```json
{
 "trajets": [
  {
   "etat": "arrived",
   "message": null,
   "duree": 5.1450000000000005,
   "chemin": 1.8404852271594125,
   "rotation": 1.3820700771404248,
   "ecart_cap_max": 4.83901104467963,
   "vitesse_max": 0.46060114440001737,
   "reculs": 0,
   "contacts": 0,
   "erreur_m": 0.014046293264371975
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 5.205000000000001,
   "chemin": 1.7900993124127562,
   "rotation": 2.7349548525360756,
   "ecart_cap_max": 3.0623431935742222,
   "vitesse_max": 0.4607257155968067,
   "reculs": 0,
   "contacts": 0,
   "erreur_m": 0.0034187552368562892
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 3.0600000000000005,
   "chemin": 1.257524326874687,
   "rotation": 0.09103658243152779,
   "ecart_cap_max": 8.173193826634131,
   "vitesse_max": 0.46050725907295653,
   "reculs": 0,
   "contacts": 0,
   "erreur_m": 0.011048644896621274
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 8.340000000000002,
   "chemin": 3.0702684818138093,
   "rotation": 4.036177479428619,
   "ecart_cap_max": 3.003248170342173,
   "vitesse_max": 0.45997601064625515,
   "reculs": 0,
   "contacts": 0,
   "erreur_m": 0.01629417405784126
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 4.055,
   "chemin": 1.6759254728199617,
   "rotation": 0.18254015915597366,
   "ecart_cap_max": 0.8170028028028941,
   "vitesse_max": 0.4619741837933521,
   "reculs": 0,
   "contacts": 0,
   "erreur_m": 0.02947967723471908
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 5.790000000000003,
   "chemin": 1.9833259707009956,
   "rotation": 3.5304826455768215,
   "ecart_cap_max": 2.427802397750054,
   "vitesse_max": 0.46071481565894346,
   "reculs": 0,
   "contacts": 0,
   "erreur_m": 0.012781801628533955
  },
  {
   "etat": "arrived",
   "message": null,
   "duree": 3.615000000000002,
   "chemin": 1.478351384415686,
   "rotation": 0.3778353233881626,
   "ecart_cap_max": 10.150000865698365,
   "vitesse_max": 0.4603941667515515,
   "reculs": 0,
   "contacts": 0,
   "erreur_m": 0.02348107387010617
  }
 ],
 "cap_deg": [
  0.43188807777635135,
  0.6579874383548238,
  0.6636330243691542,
  0.8680065151159955,
  0.866813387511343,
  0.8499574749761035,
  0.835908294451174
 ],
 "ecart_max_m": 0.2249953209901142,
 "cases_obstacle": 756
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,989 sur la pire seconde.
