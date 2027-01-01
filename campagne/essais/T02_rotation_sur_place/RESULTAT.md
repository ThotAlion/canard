# T02 – Rotation sur place

**CONFORME** · essai du 2026-12-31 16:18 · monde « banc »

Un tour complet à 4,4 rad/s dans chaque sens, au centre du banc.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| MOB-003 | Angle parcouru au minimum | 573 ° | ≥ 360 ° | conforme |
| MOB-003 | Déplacement maximal du centre | 0,232 mm | ≤ 50 mm | conforme |
| MOB-005 | Vitesse de rotation établie minimale | 4,39 rad/s | ≥ 4 rad/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Un tour vers la gauche à 4,4 rad/s |
| 3,3 s | Un tour vers la droite à 4,4 rad/s |

## Mesures

```json
{
 "deplacement_centre_mm": [
  0.23202192966334143,
  0.2240364402174306
 ],
 "vitesse_rad_s": [
  4.394477281650762,
  4.39407845461458
 ],
 "angle_deg": [
  572.8202970744037,
  587.1252769099771
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 1 sur la pire seconde.
