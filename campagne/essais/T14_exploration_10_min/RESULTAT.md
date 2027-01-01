# T14 – Exploration autonome de 10 minutes

**CONFORME** · essai du 2026-12-31 16:33 · monde « appartement »

Exploration autonome de 10 min dans l'appartement. Un contact compte comme une faute si l'objet était visible des télémètres : 100 mm de large au moins et présent à la hauteur des faisceaux (105 mm).

[Voir la vidéo](video.mp4) · [Procédure](essai.py)

## Critères

| Exigence | Critère | Mesuré | Attendu | Verdict |
|---|---|---|---|---|
| CTL-004 | Durée effectuée | 600 s | ≥ 600 s | conforme |
| CTL-004 | Mode à la fin | explore | = explore | conforme |
| CTL-004 | Chutes | 0 | = 0 | conforme |
| CTL-004 | Contacts avec un obstacle visible | 0 | = 0 | conforme |

## Déroulement

| Temps | Étape |
|---|---|
| 0,0 s | Exploration autonome |

## Mesures

```json
{
 "chemin_m": 82.0,
 "cases_de_50_cm_visitees": 38,
 "contacts": [],
 "contacts_visibles": []
}
```

Facteur temps réel du simulateur : 1 en moyenne, 0,931 sur la pire seconde.
