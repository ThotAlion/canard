# T16 – Pilotage web au clavier

**CONFORME** · essai du 2026-12-31 16:12 · monde « banc »

Un vrai navigateur ouvre la page du robot, clique sur « Pilotage » et appuie sur les touches du clavier : flèches, puis Z, S, Q, D, A et E d'un clavier AZERTY.

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| IHM-001 | Page servie (code HTTP) | 200 | = 200 | conforme |
| IHM-007 | Touches donnant le bon mouvement sur 10 | 10 | = 10 | conforme |
| IHM-007 | Vitesse maximale après relâchement | 0,0026 m/s | ≤ 0,01 m/s | conforme |
| IHM-002 | Mode choisi depuis la page | explore | = explore | conforme |
| IHM-002 | Arrêt d'urgence depuis la page | oui | = oui | conforme |
| IHM-002 | Images de caméra affichées | 2 | = 2 | conforme |
| IHM-002 | Erreurs JavaScript | 0 | = 0 | conforme |
| IHM-003 | Cadence de la télémétrie | 16,9 Hz | ≥ 10 Hz | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Touche ↑ : avancer |
| 2,4 s | Touche ↓ : reculer |
| 4,6 s | Touche ← : tourner sur place à gauche |
| 6,9 s | Touche → : tourner sur place à droite |
| 9,2 s | Touche Z : avancer |
| 11,5 s | Touche S : reculer |
| 13,8 s | Touche Q : tourner sur place à gauche |
| 16,1 s | Touche D : tourner sur place à droite |
| 18,3 s | Touche A : se décaler à gauche |
| 20,6 s | Touche E : se décaler à droite |
| 22,6 s | Exploration puis arrêt d'urgence depuis la page |

## Mesures

```json
{
 "vitesse_apres_relachement": [
  0.0023999837428266752,
  0.001855604023675723,
  0.001930830715133474,
  0.001775079197799338,
  0.0023516305415472883,
  0.0021981507123957408,
  0.0018442784675005476,
  0.0017555532638480788,
  0.002585123875219101,
  0.0018512220908881902
 ],
 "erreurs_page": [],
 "avant_m__gauche_m__rotation_deg": {
  "↑": [
   0.406,
   0.0,
   0.0
  ],
  "↓": [
   -0.365,
   0.0,
   -0.0
  ],
  "←": [
   -0.002,
   -0.0,
   124.5
  ],
  "→": [
   -0.0,
   -0.0,
   -122.0
  ],
  "Z": [
   0.406,
   -0.007,
   -1.0
  ],
  "S": [
   -0.371,
   0.0,
   -0.0
  ],
  "Q": [
   -0.002,
   -0.0,
   123.8
  ],
  "D": [
   -0.0,
   -0.0,
   -126.0
  ],
  "A": [
   0.011,
   0.376,
   -1.8
  ],
  "E": [
   0.006,
   -0.372,
   1.0
  ]
 }
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,999 sur la pire seconde.
