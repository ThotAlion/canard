# T38 – Arrêt au coin d'un trou

**CONFORME** · essai du 2026-12-31 16:50 · monde « banc »

Le robot longe une fosse en biais (20°), tête en avant, et aborde son coin. On relève de combien une roue dépasse le bord, pour quatre passages plus ou moins près du coin, à la vitesse d'exploration et à la vitesse maximale.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| SAF-001 | Chutes d'une roue sur 8 passages | 0 | = 0 | conforme |
| SAF-001 | Dépassement maximal d'une roue au-delà du bord | -43,7 mm | ≤ 0 mm | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Coin de la fosse à 0,20 m/s, centre du robot à 40 mm du bord |
| 3,4 s | Coin de la fosse à 0,20 m/s, centre du robot à 55 mm du bord |
| 6,8 s | Coin de la fosse à 0,20 m/s, centre du robot à 70 mm du bord |
| 10,2 s | Coin de la fosse à 0,20 m/s, centre du robot à 85 mm du bord |
| 13,6 s | Coin de la fosse à 0,46 m/s, centre du robot à 40 mm du bord |
| 15,8 s | Coin de la fosse à 0,46 m/s, centre du robot à 55 mm du bord |
| 18,0 s | Coin de la fosse à 0,46 m/s, centre du robot à 70 mm du bord |
| 20,2 s | Coin de la fosse à 0,46 m/s, centre du robot à 85 mm du bord |

## Mesures

```json
{
 "depassement_mm": {
  "0.2 m/s, 40 mm": -73.1,
  "0.2 m/s, 55 mm": -73.4,
  "0.2 m/s, 70 mm": -72.4,
  "0.2 m/s, 85 mm": -73.1,
  "0.46 m/s, 40 mm": -43.7,
  "0.46 m/s, 55 mm": -50.2,
  "0.46 m/s, 70 mm": -51.8,
  "0.46 m/s, 85 mm": -51.2
 }
}
```

Facteur temps réel du simulateur : 0,998 en moyenne, 0,988 sur la pire seconde.
