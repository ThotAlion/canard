# T26 – Autonomie des deux batteries (extrapolée)

**CONFORME** · essai du 2026-12-31 16:39 · monde « appartement »

Consommation relevée pendant 2 min d'exploration, puis décharge calculée jusqu'à 80 % à cette puissance. Ce n'est pas un essai de 6 h : le résultat dépend des hypothèses de consommation de sim/battery.py.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| ENE-003 | Autonomie moteurs à 80 % de décharge | 42,3 h | ≥ 6 h | conforme |
| ENE-004 | Autonomie informatique à 80 % de décharge | 8,32 h | ≥ 6 h | conforme |
| ENE-004 | Idem, Raspberry Pi à pleine charge (6,2 W) | 6,88 h | ≥ 6 h | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Exploration continue : relevé des consommations |

## Mesures

```json
{
 "puissance_batterie_W": {
  "motor": 0.7383540566390819,
  "it": 9.02672266810829
 },
 "autonomie_moteurs_h": 42.3,
 "autonomie_informatique_h": 8.316666666666666,
 "autonomie_informatique_pi_pleine_charge_h": 6.883333333333334
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,977 sur la pire seconde.
