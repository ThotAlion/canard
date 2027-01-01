# Mécanique du canard

![Le canard](rendus/01_trois_quarts.png)

Maquette 3D articulée : ouvrir [visionneuse.html](visionneuse.html) dans un navigateur. Cotes principales : [plan_ensemble.pdf](plan_ensemble.pdf). Contrôles : [VERIFICATION.md](VERIFICATION.md).

## Fichiers à utiliser

| Procédé | Fichiers | Matière |
|---|---|---|
| Découpe laser | `laser/PLANCHE_*.dxf` (planches de 600 × 400 déjà remplies) ou une pièce par fichier | contreplaqué de bouleau 4 et 3 mm ; PMMA fluorescent cyan et magenta, 3 mm |
| Impression 3D | `impression/*.stl`, posées à plat ; `x3` = 3 exemplaires | PLA ou PETG, couches de 0,2 mm, 3 parois, 30 % |
| Mousse | [mousse/gabarits_mousse_echelle_1.pdf](mousse/gabarits_mousse_echelle_1.pdf) | plaques de polystyrène extrudé (XPS) de 20 mm |
| Habillage souple | [mousse/gabarits_eva_echelle_1.pdf](mousse/gabarits_eva_echelle_1.pdf) | mousse EVA de 3 mm, au cutter |
| Achats | [nomenclature.csv](nomenclature.csv) | |
| Reprise en CAO | `canard.step` | |

Dans les DXF, le calque `DECOUPE` (rouge) est à couper, `REPERE` (bleu) à ignorer ou à graver. Les cotes sont nominales : la largeur du trait laser n'est pas compensée.

**Ne jamais couper le XPS au laser** : il s'enflamme et dégage des fumées toxiques.

## Tailler la mousse

Le canard est à facettes : chaque tranche se coupe **en ligne droite entre deux gabarits**, sans sculpture.

1. Imprimer le PDF à 100 %, sans ajustement à la page. Vérifier que le trait de contrôle mesure 100 mm.
2. Coller les demi-gabarits sur du carton fort, ou découper au laser `mousse/gabarits_fil_chaud.dxf` dans du contreplaqué de 3 mm.
3. Corps : pour la tranche F1, épingler le gabarit A dessous et B dessus, axes alignés. Faire glisser le fil chaud (ou une lame longue) du point 1 au point 2, puis 3, etc., en touchant les deux gabarits.
4. Même chose pour F2 (B, C), F3 (C, D) et F4 (D, E).
5. Couper les vides centraux droit, puis les poches des caméras dans F1 et F2. Creuser autour de F2, 3,5 mm au-dessus de son bord inférieur, la gorge de 4 mm du cordon A21.
6. Tête : F6 entre T1 et T2 (deux exemplaires en miroir), F7 entre T2 et T3 (idem). L'évidement de F6 détache deux petits morceaux du dessous : les recoller sur la joue F7.
7. Queue F5 (trois plaques collées) : profil, puis vue de dessus, puis ajuster le dessous sur le corps.
8. Coller à la colle sans solvant (PU ou acrylique). Poncer au grain 180, enduire, peindre à **l'acrylique à l'eau** : les bombes à solvant dissolvent le XPS.

| Tranche | Couleur proposée |
|---|---|
| F1, joue droite F7, jupe, ceinture, ailes | noir mat |
| F2 à F6, joue gauche F7 | jaune |
| Bec, palmes E5 | orange |

## Assembler

1. **Base.** Visser les 3 moteurs de roue sur les équerres I3, puis les équerres sous L1. Monter les moyeux I9 et les roues. Visser les 6 supports I5 et leurs capteurs sur L1.
2. **Batterie 3S.** La sangler sur L1, au centre. Elle sort par l'avant, derrière la trappe.
3. **Étage électronique.** Poser L2 sur les entretoises de 35 mm. Y fixer les 8 supports I4, la batterie 2S, le Raspberry Pi, la carte capteurs et les régulateurs.
4. **Cou.** Visser M4 sous le pont L4, palonnier vers le haut. Visser le berceau I1 sur la tourelle L5, puis la tourelle sur le palonnier. Glisser M5 dans le berceau.
5. **Mettre les moteurs du cou à leur position milieu avant de visser les flasques L6**, avec les anneaux L7 déjà enfilés. L'entretoise I10 relie les flasques à mi-hauteur.
6. **Tête.** Visser le second berceau I1 et l'étrier I2 sous la platine L8, puis M6 et M7. Visser la fourche du bec I7 sur le palonnier et le contre-palonnier de M7, et le demi-bec I6 sur la languette.
7. Visser le pont sur L3 (entretoises de 25 mm), puis L3 sur les entretoises de 30 mm. Passer les câbles par le trou de L3, en laissant une boucle libre pour ± 60° de rotation.
8. **Mousse.** Coller F1 à F4 ensemble, sans les coller à L3 : l'ensemble se pose par-dessus le cou, sans la tête. Tenir par 4 aimants. La tête en mousse se referme en deux moitiés autour de la platine.
9. Coller les ailes E4 sur les flancs : le bas de l'aile à 160 mm du sol, la pointe vers la queue. Incruster les palmes E5 dans la jupe.
10. Coller la jupe et la ceinture sur la tranche des plateaux. Vérifier que rien n'entre dans les 14 fenêtres des capteurs.

## Poser les néons

| Repère | Où | Longueur |
|---|---|---|
| A17 | tranche du plateau L2, cyan | 0,73 m |
| A18 | bord de chaque aile, magenta | 2 × 0,37 m |
| A19, A20 | plumes de chaque aile, cyan | 2 × 0,12 m et 2 × 0,06 m |
| A21 | gorge entre le noir et le jaune, magenta | 0,73 m |
| A22 | sous le plateau L1, violet | 3 × 60 mm |
| A14, A15 | œil et monocle | anneaux de 12 LED |

- Prendre un cordon LED souple de 4 mm sous 5 V (LED sous silicone). Le fil électroluminescent demande un convertisseur haute tension : à éviter ici.
- Brancher l'éclairage sur le régulateur 5 V des moteurs, **avant** l'interrupteur `MOTOR_EN`, avec son propre fusible.
- Régler le courant de chaque élément : **1,5 W au total**. Au-delà d'environ 2 W, les 6 h d'autonomie ne sont plus tenues.
- Éclairer les lames de PMMA par la tranche, avec une LED collée au pied de chaque lame.
- Passer les fils des ailes et de la ligne de flottaison par un connecteur, pour pouvoir retirer le corps.

## Visserie

M3 pour les plateaux, M2 autotaraudeuses pour les XL330 (dans les trous d'origine du boîtier et du palonnier). La longueur est à choisir selon la notice du moteur : trop longue, la vis abîme l'intérieur.

## À vérifier avant de tout découper

- **Roues** : le modèle n'est pas choisi. L'encoche de L1 accepte 24 mm de large ; le moyeu I9 est à adapter à l'alésage de la roue achetée.
- **Batteries, caméras, cartes** : dimensions types. Mesurer les pièces reçues et corriger `pieces.py` si besoin.
- **Découper d'abord une paire L6 et imprimer un berceau I1** pour contrôler l'ajustement sur un vrai XL330.

## Modifier la maquette

Tout est paramétré dans [pieces.py](pieces.py). Depuis ce dossier :

```powershell
uv venv --python 3.13 .venv-cao
uv pip install -p .venv-cao -r requirements.txt
.venv-cao\Scripts\python verifier.py               # collisions, champs des capteurs, stabilité, couples
.venv-cao\Scripts\python plans.py                  # DXF, STL, STEP, PDF
.venv-cao\Scripts\python maillages.py maillages    # puis visionneuse.py maillages
```

Les images de synthèse demandent Blender (`uv pip install bpy`) : voir [rendu.py](rendu.py).

## Sources

- Cotes du XL330 relevées sur le maillage du dépôt public [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/main/low_cost_robot_arm) (boîtier 20 × 34 × 23 mm, axe à 9,5 mm du bout, 4 trous sur Ø 12). Le plan officiel n'a pas pu être téléchargé.
- Montage : [notice ROBOTIS du XL330-M288](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/).
