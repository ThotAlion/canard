# T24 – Batterie moteurs faible puis vide

**CONFORME** · essai du 2026-12-31 16:36 · monde « banc »

La batterie moteurs passe de pleine à faible, puis à vide, pendant la marche.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| ENE-005 | Erreur maximale de tension | 0,0136 % | ≤ 2 % | conforme |
| ENE-006 | Alerte de batterie faible | oui | = oui | conforme |
| ENE-006 | Le robot roule encore | 0,15 m/s | ≥ 0,12 m/s | conforme |
| SAF-012 | Délai avant arrêt, minimum | 2,04 s | ≥ 2 s | conforme |
| SAF-012 | Délai avant arrêt, maximum | 2,04 s | ≤ 3 s | conforme |
| SAF-012 | Remise en marche refusée (code HTTP) | 409 | = 409 | conforme |
| SAF-012 | Vitesse après recharge | 0,2 m/s | ≥ 0,17 m/s | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Batterie moteurs à 100% |
| 1,6 s | Batterie moteurs à 50% |
| 3,1 s | Batterie moteurs à 20% |
| 4,6 s | Batterie moteurs faible : alerte attendue |
| 6,2 s | Batterie moteurs vide : arrêt attendu après 2 s |
| 10,2 s | Batterie rechargée |

## Mesures

```json
{
 "erreurs_tension_pct": [
  0.011909015124442607,
  0.013061650992678238,
  0.013642564802187365
 ],
 "defaut": "batterie vide : moteurs"
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
