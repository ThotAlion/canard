# Contrôles de la maquette

Produit par `python verifier.py`. Calculs sur la maquette, pas des mesures.

| Exigence | Contrôle | Valeur | Limite | Verdict |
|---|---|---|---|---|
| MEC-003 | Pièces qui se traversent (posture de roulage et course du cou) | 0  | ≤ 0  | conforme |
| MEC-002 | Pièces dans le champ des 14 télémètres | 0  | ≤ 0  | conforme |
| MEC-001 | Rayon maximal du corps, sous z 171 (E1/1 Jupe) | 119,5 mm | ≤ 120 mm | conforme |
| MEC-001 | Demi-largeur maximale | 119,5 mm | ≤ 120 mm | conforme |
| MEC-001 | Rayon maximal en roulant, tête et queue comprises (I6/1 Demi-bec supérieur) | 160 mm | ≤ 160 mm | conforme |
| MEC-001 | Hauteur maximale en roulant | 343 mm | ≤ 350 mm | conforme |
| MEC-001 | Rayon maximal, cou tourné de 60° | 147,9 mm | ≤ 160 mm | conforme |
| MEC-007 | Garde au sol | 30 mm | ≥ 25 mm | conforme |
| MEC-004 | Masse totale | 2,03 kg | ≤ 2,6 kg | conforme |
| MEC-004 | Marge au basculement en freinant à 1.2 m/s² | 23,6 mm | ≥ 20 mm | conforme |
| MEC-004 | Marge au basculement à l'arrêt, cou tendu vers l'avant | 34,3 mm | ≥ 20 mm | conforme |
| MEC-005 | Couple de maintien, axe « cou », en part du couple de blocage | 11,2 % | ≤ 20 % | conforme |
| MEC-005 | Couple de maintien, axe « tete », en part du couple de blocage | 8,1 % | ≤ 20 % | conforme |
| MEC-005 | Couple de maintien, axe « bec », en part du couple de blocage | 0,5 % | ≤ 20 % | conforme |
| ENE-003 | Autonomie de la batterie moteurs avec cou et éclairage | 6,8 h | ≥ 6 h | conforme |

- Centre de gravité : x 9, y -5, z 103 mm. Tête et bec : 102 g.
- Freinage qui ferait basculer le robot : 3,5 m/s² (logiciel : 1,2 m/s²),
- Cou tendu et tête baissée, le bec dépasse jusqu'à 177 mm du centre : réservé à l'arrêt.
- Masses estimées par procédé (g) : laser 376, achat 1306, impression 65, mousse 84, eva 20, visserie et câbles 180 (estimation).
