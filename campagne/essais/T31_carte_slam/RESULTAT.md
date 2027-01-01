# T31 – Carte et localisation (SLAM) avec une odométrie faussée

**CONFORME** · essai du 2026-12-31 17:09 · monde « appartement »

Une roue est 1 % plus petite que prévu, ce qui fausse l'odométrie. Le robot construit sa carte en explorant pendant 4 min, sans étalonnage. On compare alors au monde vrai la pose recalée sur la carte, l'odométrie seule et la position des obstacles de la carte.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-008 | Erreur de position maximale | 0,0842 m | ≤ 0,25 m | conforme |
| CTL-008 | Erreur de cap maximale | 1,83 ° | ≤ 4 ° | conforme |
| CTL-008 | Cases « obstacle » à 0,15 m au plus d'un obstacle réel | 99,5 % | ≥ 90 % | conforme |
| IHM-008 | Cases de la carte affichées par la page | 32832 | ≥ 1000 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Construction de la carte, avec une roue usée de 1 % |
| 239,7 s | Contrôle de la carte |

## Mesures

```json
{
 "slam_mediane_m_deg": [
  0.042397736650257783,
  0.2506546197002161
 ],
 "slam_max_m_deg": [
  0.08417237885266199,
  1.8350353159154627
 ],
 "slam_final": [
  0.03383841975725876,
  0.06756190621358389
 ],
 "odometrie_seule_max_m_deg": [
  0.11405680580373584,
  2.4744639393753367
 ],
 "odometrie_seule_finale": [
  0.05755983024513143,
  1.0415449148371
 ],
 "recalages": 34,
 "zero_gyro_deg_s": 0.2479487179487139,
 "surface_libre_m2": 45.330000000000005,
 "cases_obstacle": 1493
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,982 sur la pire seconde.
