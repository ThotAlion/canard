# T15 – Précision de l'odométrie sur 2 m

**CONFORME** · essai du 2026-12-31 16:34 · monde « banc »

Quatre lignes droites de 2 m, sous quatre caps différents : comparaison de l'odométrie et de la pose vraie.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-006 | Erreur de position maximale | 0,0744 % de la distance | ≤ 5 % de la distance | conforme |
| CTL-006 | Dérive de cap maximale | 0,0096 °/m | ≤ 1 °/m | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | 2 m en ligne droite, robot orienté à 0° |
| 11,2 s | 2 m en ligne droite, robot orienté à 90° |
| 22,3 s | 2 m en ligne droite, robot orienté à 180° |
| 33,5 s | 2 m en ligne droite, robot orienté à 270° |

## Mesures

```json
{
 "erreur_position_pct": [
  0.0721831774717234,
  0.07097522541307796,
  0.07438973372986939,
  0.07061220375639204
 ],
 "erreur_cap_deg_par_m": [
  0.007773061122767727,
  0.004933003290837122,
  0.009611443065149826,
  0.00852260690225332
 ]
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,996 sur la pire seconde.
