# T36 – Panne de la centrale inertielle en marche

**CONFORME** · essai du 2026-12-31 16:49 · monde « appartement »

La centrale inertielle cesse de répondre pendant l'exploration, puis revient. Le robot doit le signaler et continuer avec le cap déduit des roues, sans saut de cap ni à la panne ni au retour.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| PER-011 | Délai de signalement de la panne | 0,035 s | ≤ 0,5 s | conforme |
| PER-011 | Délai de remise en service | 0,335 s | ≤ 3 s | conforme |
| PER-011 | Saut de cap maximal à la panne et au retour | 0,19 ° | ≤ 2 ° | conforme |
| PER-011 | Exploration poursuivie sans centrale | explore | = explore | conforme |
| PER-011 | Chemin parcouru sans centrale en 30 s | 4,92 m | ≥ 2 m | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Exploration avec la centrale inertielle |
| 15,0 s | Centrale muette : cap déduit des roues |
| 45,7 s | Centrale rétablie |

## Mesures

```json
{
 "sauts_cap_deg": [
  0.1901396415698148,
  0.18238768381466364
 ],
 "delais_s": [
  0.03500000000000014,
  0.33500000000000085
 ],
 "chemin_sans_centrale_m": 4.923622161261206,
 "cap_max_sans_centrale_deg": 0.8854103670229967
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,991 sur la pire seconde.
