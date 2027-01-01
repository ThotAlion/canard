# CANARD : dossier d'exigences (RBE)

| | |
|---|---|
| Système | Robot mobile d'intérieur holonome « Canard » |
| Version | 0.6, à valider |
| Date | 2027-01-01 |
| Évolutions 0.2 | moteurs XL-330 au lieu de XL-320 ; deux batteries LiPo, 6 h d'autonomie ; pilotage aux flèches du clavier ; critères précisés pour la campagne |
| Évolutions 0.3 | rotation et translation latérale au clavier (ZQSD, A, E) ; carte construite par SLAM à partir des 8 télémètres ; destination donnée par un clic sur la carte |
| Évolutions 0.4 | roues de 40 mm de rayon au lieu de 29 ; centrale inertielle, pour que la carte ne se décale plus ; télémètres TMF8820 d'une portée de 4 m au moins en intérieur ; vitesses portées au maximum des moteurs ; capteurs de sol remontés à 60 mm et inclinés à 52° en conséquence, et tournés de 30° pour voir le coin des trous |
| Évolutions 0.5 | mécanique complète : allure de canard cyberpunk, cou et bec motorisés (4 XL-330 de plus), plans de fabrication (§ 2.2 et 3.6) |
| Évolutions 0.6 | page de réglages (IHM-010) ; second algorithme de trajectoire, par programmation quadratique (CTL-015) |
| Périmètre | Robot complet : mécanique, carte capteurs, logiciel embarqué, simulateur de validation |

## 1. Objet et conventions

Ce document fixe ce que le robot doit faire et comment on le vérifiera. Chaque exigence a un identifiant stable, un énoncé unique et un critère mesurable, afin de servir de base à la future campagne de simulation.

- **doit** : exigence obligatoire. **devrait** : objectif souhaité, non bloquant.
- **Origine** : `B` = demande initiale ; `D` = choix de conception proposé, **à valider** ; `S` = dérivée de l'analyse de sécurité (§ 5).
- **Vérification** : `I` inspection, `A` analyse, `T` test unitaire, `S` simulation, `E` essai sur robot réel.
- Un identifiant supprimé n'est jamais réutilisé.

Repère robot : origine au centre, au sol ; **x vers l'avant** (caméras), **y vers la gauche**, z vers le haut ; angles positifs dans le sens trigonométrique.

## 2. Description du système

```
                     ┌──────────────── Raspberry Pi 4 ────────────────┐
  navigateur ──HTTP──┤ serveur aiohttp · commande · sécurité · carte     │
                     └──┬──────────────┬───────────────────┬──────────┘
              UART 460800│   bus TTL 1 Mbit/s│           USB │
              ┌─────────┴────────┐  ┌──┴───────────┐  ┌────┴─────┐
              │ carte capteurs   │  │ 7 × XL-330   │  │ 2 caméras│
              │ RP2040           │  │ 3 roues,     │  └──────────┘
              │ 8 ToF couronne   │  │ 3 cou, 1 bec │
              │                  │  └──────▲───────┘
              │ 6 ToF sol        │         │ alimentation moteurs
              │ centrale inert.  │         │
              └────────┬─────────┘         │
                       └── MOTOR_EN ──► interrupteur de puissance

  LiPo 2S 5 000 mAh ─► régulateur 5 V ─┬► interrupteur ─► 7 × XL-330
                                       └► éclairage néon (LED), 1,5 W au plus
  LiPo 3S 8 000 mAh ─► régulateur 5 V ─► Raspberry Pi, caméras, carte capteurs
  (tension des deux batteries mesurée par la carte capteurs)
```

### 2.1 Configuration de référence

| Élément | Valeur | Origine |
|---|---|---|
| Locomotion | 3 roues omnidirectionnelles à 120° (60°, 180°, 300°) | B |
| Actionneurs des roues | 3 Dynamixel XL330-M288-T, identifiants 1 à 3, mode vitesse, sous 5 V | B (variante M288 : D) |
| Actionneurs du cou et du bec | 4 Dynamixel XL330-M288-T, identifiants 4 à 7, mode position, même bus et même alimentation | B (nombre et modèle : D) |
| Batterie moteurs | LiPo 2S (7,4 V) 5 000 mAh, 37 Wh, régulateur 5 V | B (dimensionnement : D) |
| Batterie informatique | LiPo 3S (11,1 V) 8 000 mAh, 89 Wh, régulateur 5 V | B (dimensionnement : D) |
| Rayon des roues / rayon d'implantation | 40 mm / 90 mm | B / D |
| Encombrement | corps Ø 240 mm ; 318 mm du bec à la queue ; hauteur 343 mm ; environ 2,0 kg batteries comprises (masse estimée) | B (dépassement de la tête et de la queue), D |
| Structure | 3 plateaux de contreplaqué de 4 mm, Ø 233 mm, sur entretoises M3 | B (découpe laser), D |
| Habillage | noir et jaune ; corps et tête en XPS taillé ; jupe, ceinture, ailes et palmes en mousse EVA de 3 mm ; houppe et queue en PMMA fluorescent | B (couleurs, mousse, laser), D |
| Éclairage | néons LED cyan et magenta : flancs, ligne de flottaison, tour du robot, œil, monocle, dessous du châssis | B (disposition : D) |
| Calculateur | Raspberry Pi 4 | B |
| Carte capteurs | RP2040, liaison UART | B |
| Télémètres horizontaux | 8 ToF laser ams OSRAM TMF8820 tous les 45°, inclinés de 5,5° vers le haut ; 3 faisceaux de 11° chacun, soit 24 faisceaux | B (modèle : D) |
| Centrale inertielle | TDK ICM-42688-P sur la carte capteurs, bus I²C 0 ; seul le gyromètre vertical est utilisé | B (modèle : D) |
| Détection de trous | 6 ToF VL53L4CD tous les 60° à partir de 30° (entre les axes des roues), à 60 mm du sol, inclinés de 52° vers l'extérieur | B (solution : D) |
| Vision | 2 caméras USB à l'avant, entraxe 60 mm | B (interface : D) |

**Pourquoi le XL330-M288.** Codeur absolu sur 360°, vitesse asservie en interne, mesure du courant et arrêt automatique si le bus se tait. Sous 5 V : 103 tr/min à vide (10,8 rad/s) et 0,52 N·m de couple de blocage.

**Pourquoi 0,46 m/s et 4,4 rad/s.** C'est le maximum de ces moteurs avec des roues de 40 mm. À vide sous 5 V, le XL330-M288 tourne à 10,8 rad/s ; les frottements ramènent la vitesse tenable à environ 10 rad/s (93 %), une hypothèse à vérifier sur le robot. D'où :

| Mouvement | Calcul | Vitesse maximale |
|---|---|---|
| Vers l'avant | 10 × 0,040 / sin 60° | 0,46 m/s |
| De côté, dans l'axe d'avance d'une roue | 10 × 0,040 | 0,40 m/s |
| Sur place | 10 × 0,040 / 0,090 | 4,4 rad/s |

En contrepartie, la force de poussée baisse de 28 % par rapport aux roues de 29 mm, à couple moteur égal.

**Pourquoi le TMF8820.** La portée du VL53L1X tombe vite sur les surfaces sombres. Le TMF8820 annonce en intérieur (350 lux) 5 m sur une cible blanche et 4 à 5 m sur une cible grise à 18 %, et calcule les distances dans la puce. Écartés : VL53L4CX (2,1 m sur du gris à 17 %) ; TF-Luna et TFmini-S (faisceau de 2°, aveugles sous 10 à 20 cm). Sources : [fiche TMF882X](https://cdn.sparkfun.com/assets/0/d/8/3/a/TMF8828_datasheet.pdf), [fiche VL53L4CX](https://cdn.sparkfun.com/assets/6/c/7/6/0/VL53L4CX_datasheet.pdf).

**Pourquoi l'ICM-42688-P.** Bruit de 0,0028 °/s/√Hz, sensibilité à ± 0,5 % et zéro à ± 0,5 °/s, remesuré à chaque arrêt du robot. Le cap ne dépend plus ni du glissement ni du diamètre des roues.

**Pourquoi 6 capteurs de sol, entre les axes des roues.** Le robot peut partir dans toutes les directions. Le point de visée est à 189 mm du centre, les roues à 90 mm. Face à une roue (60°, 180°, 300°), il reste 189 × cos 30° − 90 ≈ 74 mm entre la détection d'un bord droit et l'arrivée de la roue ; c'est pourquoi la vitesse est limitée à 0,40 m/s hors de la marche avant. Placés dans l'axe des roues, les capteurs laisseraient 99 mm, mais verraient trop tard le coin d'un trou : une roue dépassait le bord de 3 cm en simulation. À moins de 35 cm d'un trou déjà inscrit sur la carte, les trajets se font à 0,15 m/s, car le reste de son contour n'est pas connu.

### 2.2 Mécanique

| Extérieur | Mécanique, sans la mousse |
|---|---|
| ![Canard, vue de trois quarts](../mecanique/rendus/01_trois_quarts.png) | ![Mécanique du canard](../mecanique/rendus/03_mecanique.png) |

Un canard à facettes, noir et jaune, mi-animal mi-machine : œil cyan à gauche, joue noire et monocle magenta à droite. Les traits du canard : cou en S planté à l'avant, bec en spatule, dos long, croupe relevée avec la boucle de queue du mâle, ailes repliées, palmes orange. La maquette 3D articulée s'ouvre dans un navigateur : [visionneuse.html](../mecanique/visionneuse.html). Les cotes sont sur le [plan d'ensemble](../mecanique/plan_ensemble.pdf).

**Étages, du bas vers le haut**

| Repère | Hauteur du dessous | Porte |
|---|---|---|
| L1, plateau bas | 54 mm | 3 moteurs de roue (dessous), 6 capteurs de sol, batterie 3S |
| L2, plateau milieu | 93 mm | 8 télémètres, batterie 2S, Raspberry Pi, carte capteurs, régulateurs |
| L3, plateau haut | 127 mm | 2 caméras, corps en mousse, pont du cou |
| L4, pont du cou | 156 mm | moteur de rotation M4 et tourelle |

**Articulations**

| Moteur | Mouvement | Position de l'axe | Course depuis la posture de roulage |
|---|---|---|---|
| M4 | tourner la tête à gauche ou à droite | x 59 mm, vertical | − 60° à + 60° |
| M5 | incliner le cou vers l'avant | x 59, z 190 mm | − 10° à + 20° |
| M6 | hocher la tête | x 48, z 255 mm | − 25° à + 20° |
| M7 | ouvrir le bec du bas | x 91, z 269 mm | 0° à 30° |

**Éclairage néon**

| Élément | Couleur | Matériel |
|---|---|---|
| Contour des deux ailes | magenta | A18, cordon LED souple Ø 4 mm |
| Plumes des ailes | cyan | A19 et A20, même cordon |
| Ligne de flottaison, entre le noir et le jaune | magenta | A21, même cordon, dans une gorge de la mousse |
| Tour du robot | cyan | A17, ruban sur la tranche de L2 |
| Halo au sol, sous le châssis | violet | A22, 3 rubans de 60 mm sous L1 |
| Œil et monocle | cyan, magenta | A14 et A15, anneaux de 12 LED |
| Houppe, vertèbres, collerette, queue | cyan, magenta | PMMA fluorescent, éclairé par la tranche |

**Pourquoi la tête et la queue s'arrêtent à 160 mm du centre.** Le corps garde le diamètre de 240 mm utilisé par l'évitement d'obstacles. Le bec et la queue dépassent de 40 mm, au-dessus de 170 mm de haut. Ces 40 mm sont ceux que le robot garde déjà devant un mur (SAF-004), et les trajets passent à 165 mm au moins des obstacles vus. Le pilotage manuel n'offre pas la même garantie : voir la limite n° 23.

**Pourquoi 343 mm de haut.** Le canard passe sous la table basse de l'appartement d'essai (370 mm).

**Pourquoi les caméras dans le poitrail.** Dans les yeux, elles bougeraient avec la tête et leurs câbles USB traverseraient le cou. Fixes, elles regardent toujours vers l'avant du robot.

**Fabrication**

| Procédé | Pièces | Fichiers |
|---|---|---|
| Découpe laser | L1 à L13 : contreplaqué 4 et 3 mm, PMMA 3 mm ; 5 planches de 600 × 400 mm | [laser/](../mecanique/laser/) |
| Impression 3D | I1 à I10, environ 65 g | [impression/](../mecanique/impression/) |
| Mousse taillée | F1 à F7, plaques XPS de 20 mm, coupe droite entre deux gabarits | [gabarits à l'échelle 1](../mecanique/mousse/gabarits_mousse_echelle_1.pdf) |
| Mousse souple | E1 à E5, EVA de 3 mm | [gabarits à l'échelle 1](../mecanique/mousse/gabarits_eva_echelle_1.pdf) |
| Achats | A1 à A22 | [nomenclature](../mecanique/nomenclature.csv) |

Ordre de montage, taille de la mousse et peinture : [notice de fabrication](../mecanique/README.md).

![Vue éclatée](../mecanique/rendus/04_eclate.png)

## 3. Exigences fonctionnelles

### 3.1 Mobilité

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| MOB-001 | Le robot doit se déplacer au moyen de trois roues omnidirectionnelles disposées à 120° et entraînées chacune par un XL-330. | Conformité à la configuration | B | I |
| MOB-002 | Le robot doit pouvoir se translater dans toute direction du plan sans changer de cap. | 8 directions, 1 m : écart de cap ≤ 10°, écart latéral ≤ 100 mm | B | S, E |
| MOB-003 | Le robot doit pouvoir tourner sur place. | 360° : déplacement du centre ≤ 50 mm | B | S, E |
| MOB-004 | Le robot doit atteindre la vitesse de translation maximale permise par ses moteurs sur sol dur : 0,46 m/s vers l'avant. | En régime établi : ≥ 0,44 m/s vers l'avant, ≥ 0,38 m/s dans chacune des 8 directions | B (critère : D) | S, E |
| MOB-005 | Le robot doit atteindre la vitesse de rotation maximale permise par ses moteurs : 4,4 rad/s. | ≥ 4,0 rad/s en régime établi | B (critère : D) | S, E |
| MOB-006 | Le logiciel doit réduire toutes les vitesses de roue dans la même proportion lorsqu'une consigne dépasse la capacité d'un moteur. | Direction conservée à 1° près | D | T |
| MOB-007 | Le robot doit franchir un ressaut de 3 mm (bord de tapis fin). | Franchissement à 0,2 m/s dans 8 directions | D | S, E |
| MOB-008 | L'accélération commandée ne doit pas dépasser 1,2 m/s² en translation et 10 rad/s² en rotation, hors arrêt de sécurité. | Mesure sur la consigne | D | T |

### 3.2 Perception

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| PER-001 | Le robot doit mesurer la distance aux obstacles dans 8 directions espacées de 45°. | 24 mesures (3 par télémètre) présentes dans la télémétrie | B | I, S |
| PER-002 | La portée utile de la couronne doit couvrir au moins 0,05 à 4,0 m en intérieur, sur une cible mate claire. | Erreur ≤ max(30 mm, 5 %), pour les 24 faisceaux à 4 m | B (précision : D) | S, E |
| PER-003 | Chaque télémètre de la couronne doit être rafraîchi à 20 Hz au moins. | Âge de la mesure ≤ 60 ms à l'émission de la trame | D | S, E |
| PER-004 | Le robot doit détecter toute dénivellation descendante de 30 mm ou plus sous un point de visée. | 100 % des passages | B | S, E |
| PER-005 | La détection de trous doit couvrir toutes les directions de déplacement. | Balayage du bord à 360° par pas de 15° | S | A, S |
| PER-006 | Les capteurs de sol doivent être rafraîchis à 50 Hz au moins. | Âge de la mesure ≤ 25 ms à l'émission de la trame | S | S, E |
| PER-007 | Une mesure de sol absente ou invalide doit être traitée comme un trou. | Injection de défaut | S | S, E |
| PER-008 | Un ressaut de 10 mm ou moins ne doit pas déclencher la détection de trou. | Aucun faux positif sur tapis et seuils | D | S, E |
| PER-009 | Le robot doit acquérir les images de deux caméras frontales à 640 × 480 et 10 images/s au moins. | Mesure du débit par caméra | B (débit : D) | S, E |
| PER-010 | La perte d'une caméra ne doit pas interrompre les autres fonctions. | Débranchement en marche ; reprise ≤ 5 s après retour | D | S, E |
| PER-011 | Le robot doit mesurer sa rotation avec une centrale inertielle, en corriger seul le zéro à l'arrêt, et continuer avec ses roues si elle tombe en panne. | Panne signalée en 0,5 s au plus ; saut de cap ≤ 2° à la panne et au retour ; exploration poursuivie | B (critère : D) | T, S, E |

### 3.3 Conduite et modes

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| CTL-001 | Le robot doit proposer les modes `idle` (moteurs coupés), `teleop`, `explore` et `goto` (rejoindre un point). | Transitions par l'API | D | T, S |
| CTL-002 | Le robot doit démarrer en mode `idle`. | Aucun mouvement au démarrage | S | T, S |
| CTL-003 | En `teleop`, le robot doit suivre une consigne de vitesse (vx, vy, ωz) du repère robot. | Erreur ≤ 15 % en régime établi | D | S, E |
| CTL-004 | En `explore`, le robot doit se déplacer seul sans collision ni chute. | 10 min dans l'appartement test : 0 chute, 0 contact avec un obstacle visible des ToF (largeur ≥ 100 mm, présent à la hauteur des faisceaux) | D | S, E |
| CTL-005 | La boucle de commande doit fonctionner à 50 Hz. | Période moyenne 20 ms ± 1 ms ; 99 % des périodes ≤ 30 ms | D | S, E |
| CTL-006 | Le robot doit estimer sa pose (x, y, cap) par odométrie : distance des roues, cap de la centrale inertielle. | Dérive ≤ 5 % de la distance et ≤ 1°/m sur ligne droite de 2 m | D | S, E |
| CTL-008 | Le robot doit construire une carte de son environnement avec ses 8 télémètres et s'y localiser (SLAM). | Une roue 1 % plus petite, sans étalonnage, 4 min d'exploration : position ≤ 0,25 m, cap ≤ 4°, 90 % des cases « obstacle » à 0,15 m au plus d'un obstacle réel | B (critère : D) | T, S, E |
| CTL-009 | En `goto`, le robot doit calculer un trajet vers le point demandé et le rejoindre. | Arrêt à 0,10 m au plus du point, 0 contact, 0 chute | B (critère : D) | T, S, E |
| CTL-010 | Pendant un trajet, l'avant du robot doit rester aligné avec son vecteur vitesse. | Écart ≤ 10° au-dessus de 0,05 m/s ; seule exception : le recul de sécurité devant un trou ou après un choc | B (critère : D) | T, S, E |
| CTL-011 | Le robot doit parcourir le trajet le plus vite possible, dans la limite de la vitesse sûre. | 0,40 m/s atteints ; durée ≤ 1,25 fois le temps idéal (plus court chemin à 0,46 m/s et rotation initiale à 4,4 rad/s) | B (critère : D) | S, E |
| CTL-012 | Le robot doit recalculer son trajet si un obstacle ou un trou inconnu le coupe, et renoncer en l'expliquant si le point est inaccessible. | Fosse inconnue contournée sans chute ; abandon avec un message ; arrêt immédiat par changement de mode ou arrêt d'urgence | S | T, S, E |
| CTL-014 | La carte ne doit pas se décaler, y compris au passage du pilotage à l'exploration et pendant les rotations rapides. | 50 s de pilotage avec rotations jusqu'à 4,4 rad/s, puis 2 min 30 d'exploration : rotation de la carte ≤ 3° pendant l'exploration ; depuis le départ, cap ≤ 6° et position ≤ 0,15 m à tout instant | B (critère : D) | T, S, E |
| CTL-015 | Le robot doit proposer deux algorithmes de génération de trajectoire, la poursuite et la programmation quadratique (QP), que l'on peut changer sans redémarrer. | Poursuite par défaut ; but atteint avec les deux ; trajectoire QP dans la zone libre et dans les limites des moteurs ; poursuite en secours si le calcul échoue | B (critère : D) | T, E |
| ~~CTL-013~~ | *Supprimée en 0.4 : étalonnage des roues rendu inutile par la centrale inertielle (PER-011).* | – | – | – |
| ~~CTL-007~~ | *Supprimée en 0.2 : le codeur du XL-330 couvre 360°, il n'y a plus de zone aveugle.* | – | – | – |

### 3.4 Interface utilisateur

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| IHM-001 | Le programme du Raspberry Pi doit exposer un serveur aiohttp. | Port 8080 | B | I, S |
| IHM-002 | Le serveur doit fournir une page de pilotage : déplacement, mode, arrêt d'urgence, capteurs, images. | Navigateur récent, ordinateur et mobile | D | I, S |
| IHM-003 | Le serveur doit diffuser la télémétrie par WebSocket à 10 Hz au moins. | Mesure du débit | D | S |
| IHM-004 | Le serveur doit diffuser chaque caméra en MJPEG et fournir une image fixe. | Lecture par navigateur | D | S |
| IHM-005 | Une commande invalide doit être refusée sans effet sur le robot. | Code HTTP 4xx, consigne inchangée | D | T |
| IHM-006 | Le serveur doit refuser les commandes émises par une page web d'une autre origine. | Code HTTP 403 | S | T |
| IHM-007 | La page de pilotage doit permettre de conduire le robot au clavier : avancer, reculer, tourner sur place et se décaler. | Z, S ou ↑, ↓ : avancer, reculer ; Q, D ou ←, → : tourner sur place à gauche, à droite ; A, E : translation latérale à gauche, à droite ; arrêt au relâchement | B | S, E |
| IHM-008 | La page doit afficher la carte construite par le robot, avec sa position, les obstacles et les trous. | Carte mise à jour en marche | B | T, S |
| IHM-009 | Un clic sur la carte doit envoyer le robot vers ce point ; le trajet prévu doit être affiché. | 5 clics suivis d'une arrivée sur 5, d'une pièce à l'autre | B | T, S, E |
| IHM-010 | La page doit permettre de régler en marche les vitesses maximales de chaque phase, l'algorithme de trajectoire et ses paramètres, avec une infobulle d'explication par réglage. | Valeurs par défaut identiques à celles de la campagne ; valeur hors bornes refusée ; aucun réglage ne relâche une limite de sécurité | B (critère : D) | T, I |

### 3.5 Énergie

Service de référence : exploration continue dans l'appartement, caméras et télémétrie actives.

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| ENE-001 | Les moteurs doivent être alimentés par une batterie LiPo dédiée. | Conformité à la configuration | B | I |
| ENE-002 | Le Raspberry Pi, les caméras et la carte capteurs doivent être alimentés par une seconde batterie LiPo. | Aucune liaison de puissance entre les deux circuits, masse commune | B | I |
| ENE-003 | La batterie moteurs doit assurer au moins 6 h de service de référence. | ≥ 6 h avec 80 % de décharge au plus | B | S, E |
| ENE-004 | La batterie informatique doit assurer au moins 6 h de service de référence. | ≥ 6 h avec 80 % de décharge au plus, y compris Raspberry Pi à pleine charge | B | S, E |
| ENE-005 | Le robot doit mesurer et afficher la tension des deux batteries. | Erreur ≤ 2 % | D | S, E |
| ENE-006 | Le robot doit signaler une batterie faible. | Alerte sous 3,5 V par élément | D | S, E |
| ENE-007 | Si la batterie informatique est vide, le robot doit s'arrêter puis éteindre proprement le système. | Arrêt après 2 s sous 9,9 V, puis commande d'extinction | S | T, S, E |
| ENE-008 | Chaque batterie doit être protégée par un fusible et un circuit de coupure basse tension, et chargée avec équilibrage. | Présence et calibre | S | I |

### 3.6 Mécanique

Les valeurs entre parenthèses sont calculées sur la maquette ([contrôles](../mecanique/VERIFICATION.md)) ; elles restent à mesurer sur le robot.

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| MEC-001 | Le corps doit tenir dans un cylindre de 240 mm de diamètre ; en roulant, seules la tête et la queue peuvent en dépasser, au-dessus de 170 mm de haut et jusqu'à 160 mm du centre. | Corps : rayon ≤ 120 mm (119,5) ; tête et queue : ≤ 160 mm (160), tête tournée ou non ; hauteur ≤ 350 mm (343) | B (dépassement), D (valeurs) | A, E |
| MEC-002 | Aucune pièce ne doit entrer dans le champ des 8 télémètres ni des 6 capteurs de sol. | 0 pièce dans les 14 champs (0) | S | A, E |
| MEC-003 | Les pièces ne doivent pas se heurter, sur toute la course du cou et du bec autorisée par MEC-008. | 0 collision (0) | D | A, E |
| MEC-004 | Le robot doit rester stable au freinage maximal et avec le cou tendu à l'arrêt. | Masse ≤ 2,6 kg (2,0) ; marge au basculement ≥ 20 mm en freinant à 1,2 m/s² (24) et à l'arrêt cou tendu (34) | S | A, E |
| MEC-005 | Les moteurs du cou et du bec doivent tenir la tête sans s'échauffer. | Couple de maintien ≤ 20 % du couple de blocage (11 %) | D | A, E |
| MEC-006 | Le cou et le bec doivent être articulés par des moteurs. | Rotation ± 60°, inclinaison du cou − 10 à + 20°, hochement − 25 à + 20°, bec 0 à 30° | B (courses : D) | I, E |
| MEC-007 | Le robot doit avoir une garde au sol de 25 mm au moins. | ≥ 25 mm (30) | D | A, E |
| MEC-008 | Le logiciel doit limiter les courses de MEC-006 et garder le bec fermé quand l'inclinaison du cou et celle de la tête dépassent 20° à elles deux. Le cou ne doit se tendre vers l'avant qu'à l'arrêt. | Consignes hors limites refusées ou ramenées à la limite | S | T, E |
| MEC-009 | La coupure de `MOTOR_EN` doit laisser le cou descendre sans dommage ni coincement. | 10 coupures, cou tendu : aucune pièce abîmée | S | E |
| MEC-010 | Le robot doit porter un éclairage à LED de style néon « underground », alimenté par la batterie moteurs, limité à 1,5 W et allumé même après un arrêt d'urgence. | Tous les éléments du § 2.2 présents ; puissance ≤ 1,5 W ; ENE-003 toujours tenue (6,8 h) | B (style), D (puissance) | A, E |
| MEC-011 | La batterie 3S doit s'extraire par la trappe avant, sans outil. La batterie 2S doit être accessible en retirant le corps en mousse et le plateau L3. | Démonstration | D | I |
| MEC-012 | Le robot doit ressembler à un canard de style cyberpunk, noir et jaune. | Accord du demandeur sur les rendus, puis sur le robot | B | I |
| MEC-013 | Les pièces doivent être réalisables par découpe laser, impression 3D limitée et mousse taillée à la main. | Planches laser ≤ 600 × 400 mm ; ≤ 100 g de plastique imprimé (65) ; mousse taillée d'après des gabarits à l'échelle 1 | B (seuils : D) | I |

## 4. Exigences d'interface

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| INT-001 | Le Raspberry Pi et la carte capteurs doivent communiquer par UART. | 460 800 bauds, 8N1 | B (débit : D) | I |
| INT-002 | Chaque trame UART doit être protégée par un CRC-16 et porter un numéro de séquence. | Voir [ICD_UART.md](ICD_UART.md) | D | T |
| INT-003 | Une trame corrompue doit être rejetée et la synchronisation retrouvée dès la trame valide suivante. | Injection d'octets aléatoires | D | T |
| INT-004 | La carte capteurs doit émettre ses mesures à 50 Hz. | 50 Hz ± 5 % | D | S, E |
| INT-005 | Le Raspberry Pi doit piloter les XL-330 en protocole Dynamixel 2.0. | Consignes de vitesse groupées, lectures individuelles | D | T, S |
| INT-006 | La carte capteurs doit commander l'alimentation des moteurs par un signal `MOTOR_EN`, inactif par défaut. | Résistance de rappel à la masse ; signal bas pendant un reset | S | I, S |

## 5. Exigences de sécurité

### 5.1 Événements redoutés

| ID | Événement | Causes principales | Exigences associées |
|---|---|---|---|
| ER-1 | Chute dans un trou ou un escalier | Détection tardive, capteur en panne, direction non couverte | PER-004 à 007, SAF-001 à 003, SAF-007 |
| ER-2 | Collision avec une personne ou un meuble | Obstacle non vu, vitesse excessive | SAF-004, SAF-005, SAF-014 |
| ER-3 | Mouvement non commandé | Plantage du Pi, perte réseau ; un moteur conserve sa dernière consigne | SAF-006, SAF-008 à 010, SAF-015 |
| ER-4 | Échauffement ou décharge profonde | Roue bloquée, batterie vide, court-circuit | SAF-011, SAF-012, ENE-006 à 008 |
| ER-5 | Pincement par le bec ou le cou, basculement | Bec fermé sur un doigt, cou tendu en roulant | MEC-004, MEC-008, SAF-010 |

### 5.2 Exigences

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| SAF-001 | Le robot doit s'arrêter avant qu'une roue ne dépasse le bord d'un trou, quelle que soit la direction. | 0 chute sur 24 directions à 0,46 m/s, bord droit ; aucune roue au-delà du bord sur 8 passages au coin d'un trou, tête en avant | B | S, E |
| SAF-002 | Un trou détecté doit interdire tout mouvement vers lui et toute rotation, mais autoriser le recul. | Consigne acceptée seulement à 120° ou plus de la direction de chaque capteur de sol qui voit le trou | S | T, S |
| SAF-003 | Le délai entre la mesure d'un trou et l'envoi de l'ordre d'arrêt aux moteurs doit être de 60 ms au plus. | Horodatage | S | S, E |
| SAF-004 | Le robot doit ralentir puis s'arrêter devant un obstacle vu par la couronne. | Distance d'arrêt ≥ 40 mm devant un mur, à 0,46 m/s | S | S, E |
| SAF-005 | Un télémètre de couronne en panne doit limiter la vitesse à 0,10 m/s dans son secteur. | Injection de défaut | S | T, S |
| SAF-006 | Sans nouvelle consigne pendant 300 ms, la téléopération doit s'arrêter. | Robot immobile 0,7 s au plus après la dernière consigne | S | T, S |
| SAF-007 | Sans trame valide de la carte capteurs pendant 200 ms, le robot doit s'arrêter. | Consigne nulle ou moteurs coupés 300 ms au plus après la coupure | S | T, S |
| SAF-008 | La carte capteurs doit couper l'alimentation des moteurs après 250 ms sans battement de cœur du Raspberry Pi. | Arrêt brutal du programme : `MOTOR_EN` bas en 300 ms au plus | S | S, E |
| SAF-009 | Le battement de cœur doit être émis par la boucle de commande elle-même. | Blocage de la boucle = coupure moteurs | S | I |
| SAF-010 | L'arrêt d'urgence logiciel doit couper les moteurs et rester verrouillé jusqu'à un réarmement explicite. | `MOTOR_EN` bas en 100 ms ; aucune commande acceptée avant réarmement | S | T, S |
| SAF-011 | Le robot doit s'arrêter si un moteur signale un défaut ou dépasse 60 °C. | Injection de défaut | S | T, S |
| SAF-012 | Le robot doit s'arrêter si la tension de la batterie moteurs reste sous 6,6 V (3,3 V par élément) pendant 2 s. | Arrêt entre 2 et 3 s ; remise en marche refusée jusqu'à la recharge | S | T, S |
| SAF-014 | En exploration et en `goto`, le robot doit détecter qu'il est bloqué contre un obstacle non vu et reculer. | Recul engagé ≤ 1 s après le contact, avec un objet de 90 mm de haut | S | S, E |
| SAF-013 | La carte capteurs doit redémarrer seule en cas de blocage de son logiciel. | Redémarrage ≤ 1 s ; robot arrêté entre-temps ; mesures rétablies ≤ 3 s | S | S, E |
| SAF-015 | Chaque moteur doit s'arrêter de lui-même si le bus Dynamixel se tait. | Arrêt ≤ 150 ms après la coupure du bus | S | S, E |

## 6. Exigences du simulateur

| ID | Exigence | Critère d'acceptation | Orig. | Vérif. |
|---|---|---|---|---|
| SIM-001 | Le simulateur doit exécuter le binaire réel de la carte capteurs, identique à celui flashé. | Même fichier `.uf2` | B | I |
| SIM-002 | Le simulateur doit exécuter le programme réel du Raspberry Pi, sans code propre à la simulation. | Seule la configuration des ports change | B | I |
| SIM-003 | Le simulateur doit modéliser la dynamique du robot, le contact des roues omnidirectionnelles, les moteurs et la gravité. | Le robot peut glisser, basculer, tomber | B | S |
| SIM-004 | Le simulateur doit représenter un appartement de 60 m² avec pièces, portes, meubles, tapis et trous. | 10,0 × 6,0 m | B | I |
| SIM-005 | Le simulateur doit exposer un serveur aiohttp affichant la scène en 3D WebGL. | Port 8090 | B | I |
| SIM-006 | Le simulateur doit reproduire les capteurs au niveau de leur bus : registres I²C, protocole Dynamixel, flux MJPEG. | Pilotes réels inchangés | D | I |
| SIM-007 | Le simulateur devrait fonctionner en temps réel. | Facteur ≥ 0,95 sur PC de bureau | D | S |
| SIM-008 | Le simulateur doit donner accès à l'état vrai (pose, contacts, chute) pour juger les exigences. | API JSON | D | S |

## 7. Limites connues et points à trancher

| N° | Sujet | Proposition |
|---|---|---|
| 1 | ~~Moteurs XL-320~~ | Tranché en 0.2 : XL-330. |
| 2 | ~~Aucune centrale inertielle~~ | Tranché en 0.4 : ICM-42688-P (PER-011). |
| 3 | **Angles morts de la couronne** : secteurs vides de 12° entre les télémètres, objets bas sous le plan de mesure (environ 100 mm). Un pied de chaise peut être manqué. | Accepté en 0.1 : contact possible à faible vitesse, puis recul (SAF-014). Pistes : pare-chocs à contact, ou détection par caméras. |
| 4 | Le Raspberry Pi 4 n'a qu'un connecteur caméra CSI. | Deux caméras USB. |
| 5 | L'API n'a pas d'authentification. | Réseau domestique de confiance seulement ; à revoir avant toute autre utilisation. |
| 6 | Mission du robot non précisée (surveillance, jeu, transport…). | À définir : elle fixera la charge utile. |
| 7 | **Consommations non mesurées** : courant à vide du XL-330 absent de sa documentation ; Raspberry Pi estimé à 4,5 W (2,6 W au repos et 6,2 W au maximum selon le constructeur), caméras à 1 W chacune, rendement des régulateurs à 90 %. | Batteries surdimensionnées en conséquence. À mesurer sur le premier prototype. |
| 8 | ~~Sens des flèches gauche et droite~~ | Tranché en 0.3 : rotation sur place ; A et E pour se décaler. |
| 9 | **Limites du SLAM** : 24 faisceaux larges de 11° ; recalage sur les murs à moins de 2 m ; pas de correction après coup des anciennes positions. | Accepté pour un appartement. Au-delà : télémètre laser tournant. |
| 10 | La carte est perdue à l'arrêt du programme, et fausse si l'on déplace le robot à la main. | « Effacer la carte » sur la page. Sauvegarde et relocalisation à prévoir si le besoin se confirme. |
| 11 | L'exploration autonome reste à 0,20 m/s ; la vitesse maximale sert au pilotage et aux trajets. | À trancher : l'augmenter raccourcit l'exploration mais augmente le risque de contact avec les objets bas, non vus. |
| 12 | **Ressauts de plus de 3 mm** : non garantis. À 6 mm, le robot restait bloqué en simulation quand l'axe d'une roue pointait vers le bord ; l'appartement d'essai a des barres de seuil de 5 mm. | Tranché en 0.4 : exigence ramenée de 6 à 3 mm (MOB-007). Pour franchir plus haut : roues à galets plus gros. |
| 13 | **Portée réduite au soleil** : 4 m tenus sous un éclairage intérieur (350 lux). Sous une forte lumière du jour (5 000 lux, près d'une fenêtre), la fiche du TMF8820 annonce environ 1,5 à 2 m. | Accepté : usage en intérieur. |
| 14 | **À vérifier sur le premier prototype** : ordre gauche-droite des 3 faisceaux de chaque TMF8820 (il dépend du sens de montage), seuil de confiance des échos, vibrations vues par le gyromètre. | Constantes dans `robot/canard/config.py` et `firmware/src/tmf8820.c`. |
| 15 | **Rotations à pleine vitesse** : le gyromètre est juste à ± 0,5 % (fiche), soit jusqu'à 2° par tour tant que le robot n'a pas appris son défaut d'échelle. | Le SLAM estime ce défaut en roulant. Piste : le mémoriser d'un démarrage à l'autre. |
| 16 | **Objets très sombres** : une direction sans écho est considérée comme libre sur 1,2 m. Un objet qui ne renvoie rien (velours noir, vitre) serait donc tracé comme libre sur la carte. | Accepté : la détection de choc reste active. À mesurer sur le premier prototype. |
| 17 | **Coin d'un trou abordé de côté** : en marche avant (trajets, exploration), les capteurs de sol voient le coin à temps. En se décalant ou en reculant au clavier près d'un coin, une roue peut encore dépasser le bord (calcul géométrique : environ 5 % des passages au ras d'un coin à pleine vitesse). | À trancher : accepter, ou passer à 12 capteurs de sol tous les 30° (moins de 1 % selon le même calcul). |
| 18 | **Commande du cou et du bec** : le programme du Raspberry Pi ne pilote encore que les 3 moteurs de roue. MEC-006 et MEC-008 restent à programmer. | À faire avant le premier montage du cou ; vérifier que la boucle reste à 50 Hz avec 7 moteurs sur le bus. |
| 19 | **Le simulateur garde l'ancienne forme** : cylindre de 160 mm de haut, caméras à x 122, z 135 mm. La maquette les place à x 111, z 145 mm, et la tête et la queue dépassent de 40 mm. | Diamètre et capteurs inchangés, donc trajets et évitement restent représentatifs. À mettre à jour, puis rejouer la campagne : hauteur, centre de gravité (103 mm sur la maquette), caméras, cou. |
| 20 | **Cotes à vérifier sur les pièces reçues** : roues Ø 80 (modèle non choisi, moyeu I9 à adapter), batteries, caméras, cartes. Les cotes du XL-330 viennent d'un maillage public, pas du plan officiel. | Découper d'abord une paire de flasques L6 et imprimer un berceau I1 pour l'essayer sur un moteur. |
| 21 | **Résistance non calculée** : ni les chutes, ni les chocs, ni la fatigue du cou n'ont été étudiés. | Mousse remplaçable ; à éprouver sur le prototype. |
| 22 | **Force de fermeture du bec** non limitée par la mécanique. | Limiter le courant de M7 dans le moteur, puis mesurer. |
| 23 | **Bec et queue hors de l'enveloppe surveillée** : les télémètres sont à 105 mm du sol et le logiciel protège un rayon de 120 mm. Collé de côté à un mur puis tourné sur place au clavier, le robot peut le toucher du bec ou de la queue. Un meuble en surplomb, plus haut que les faisceaux, n'est pas vu. | À faire avec la commande du cou : interdire la rotation à moins de 165 mm d'un obstacle. Le bec est en plastique mince, la queue en mousse. |
| 24 | **Puissance réelle des néons** : les 1,5 W sont une limite, pas une mesure. | Régler le courant de chaque cordon et mesurer l'ensemble. À 1,5 W, l'autonomie calculée passe à 6,8 h. |

## 8. Traçabilité

| Exigences | Réalisation |
|---|---|
| PER-001 à 008, PER-011, INT-004, INT-006, SAF-008, SAF-013 | `firmware/src/` |
| MOB-002 à 008, CTL-003, CTL-006 | `robot/canard/drive.py` |
| PER-011, CTL-006 | `firmware/src/gyro.c`, `robot/canard/gyro.py` |
| INT-001 à 003 | `firmware/src/link.c`, `robot/canard/sensor_link.py` |
| INT-005, SAF-015 | `robot/canard/dxl.py` |
| SAF-001 à 007, SAF-009 à 012, ENE-006, ENE-007 | `robot/canard/safety.py`, `robot/canard/control.py` |
| CTL-001, 002, 005 | `robot/canard/control.py` |
| CTL-004, SAF-014 | `robot/canard/explore.py` |
| CTL-008, CTL-014 | `robot/canard/slam.py`, `robot/canard/mapping.py` |
| CTL-009 à 012, SAF-014 | `robot/canard/navigate.py` |
| CTL-015 | `robot/canard/trajectory.py`, `robot/canard/qp.py` |
| PER-009, PER-010 | `robot/canard/cameras.py` |
| IHM-001 à 006 | `robot/canard/server.py` |
| IHM-002, IHM-007 à 010 | `robot/canard/web/index.html` |
| IHM-010 | `robot/canard/settings.py` |
| ENE-005 | `firmware/src/main.c` |
| MEC-001 à 005, MEC-007, MEC-010 | `mecanique/pieces.py`, `mecanique/verifier.py` |
| MEC-006, MEC-011 à 013 | `mecanique/` : plans, gabarits, rendus |
| MEC-008 | à programmer |
| SIM-001 à 008 | `sim/` |

La vérification de chaque exigence est décrite et tenue à jour dans [la campagne d'essais](../campagne/RAPPORT.md).
