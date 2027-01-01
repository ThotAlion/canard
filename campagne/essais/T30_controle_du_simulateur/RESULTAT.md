# T30 – Contre-épreuve : le simulateur détecte chutes et chocs

**CONFORME** · essai du 2026-12-31 16:39 · monde « banc »

Contre-épreuve : le simulateur doit laisser tomber un robot placé au-dessus de la fosse et signaler un choc. Sans cela, « aucune chute » et « aucun contact » ne prouveraient rien.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SIM-008 | Fausse chute à plat | non | = non | conforme |
| SIM-008 | Faux choc à plat | 0 | = 0 | conforme |
| SIM-008 | Choc volontaire détecté | 1 | ≥ 1 | conforme |
| SIM-003 | Bascule dans la fosse | oui | = oui | conforme |
| SIM-003 | Altitude finale | -1,2 m | ≤ -0,5 m | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Robot à plat : ni chute ni choc |
| 1,4 s | Télémètres coupés : choc volontaire à 0,1 m/s |
| 5,2 s | Robot à cheval sur le bord de la fosse : il doit basculer |

## Mesures

```json
{}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
