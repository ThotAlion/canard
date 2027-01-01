# T35 – Passage du pilotage à l'exploration sans décalage de la carte

**CONFORME** · essai du 2026-12-31 17:16 · monde « appartement »

Pilotage manuel d'une pièce à l'autre avec de nombreuses rotations, puis passage direct en exploration pendant 2 min 30. Deux mesures : le glissement de la carte pendant l'exploration (elle ne doit plus tourner après le passage) et l'erreur totale depuis le départ, qui comprend l'effet des rotations à pleine vitesse.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-014 | Rotation de la carte pendant les 2 min 30 d'exploration | 2,33 ° | ≤ 3 ° | conforme |
| CTL-014 | Erreur de cap totale depuis le départ, rotations à pleine vitesse comprises | 4,67 ° | ≤ 6 ° | conforme |
| CTL-014 | Erreur de position maximale | 0,109 m | ≤ 0,15 m | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Pilotage manuel avec de nombreuses rotations |
| 43,4 s | Passage en exploration |

## Mesures

```json
{
 "glissement_carte_deg": 2.3344364904916612,
 "cap_max_pilotage_deg": 4.6713892536768284,
 "cap_au_passage_deg": 0.1834467966693838,
 "cap_max_exploration_deg": 3.3876083038415437,
 "position_max_exploration_m": 0.1093403636927363,
 "cap_odometrie_seule_max_deg": 9.131834401448154,
 "cap_max_pilotage_hors_rotation_rapide_deg": 3.23636439155104,
 "cap_par_30_s_deg": [
  1.47,
  1.92,
  3.27,
  3.39,
  2.98
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,949 sur la pire seconde.
