# Canard

![Le canard, vu de trois quarts](mecanique/rendus/01_trois_quarts.png)

Canard est un robot d'appartement. On clique sur une carte, et il rejoint le point choisi en contournant les meubles, sans tomber dans l'escalier. Il roule sur trois roues omnidirectionnelles. Un Raspberry Pi 4 prend les décisions, une petite carte RP2040 lit les capteurs, et le tout se cache sous un plumage de mousse noir et jaune souligné de néons.

Pour l'instant, il n'a encore jamais roulé sur un vrai parquet : il vit dans un simulateur. Ce README raconte comment il a été conçu, comment il trouve son chemin, de quoi est fait son monde virtuel, et quel corps l'attend.

1. [Écrire d'abord, simuler ensuite](#1-écrire-dabord-simuler-ensuite)
2. [Un clic sur la carte](#2-un-clic-sur-la-carte)
3. [Le monde dans lequel il apprend](#3-le-monde-dans-lequel-il-apprend)
4. [Un corps de canard](#4-un-corps-de-canard)

*Pour l'installer et le lancer : [guide d'utilisation](docs/UTILISATION.md).*

## 1. Écrire d'abord, simuler ensuite

L'histoire commence par un document, le [RBE](docs/RBE.md), ou dossier d'exigences. Il dit ce que le robot doit faire, sans dire comment. Chaque exigence porte un identifiant, une seule phrase et un critère que l'on peut mesurer. « Ne pas tomber » devient ainsi :

> **SAF-001** : le robot doit s'arrêter avant qu'une roue ne dépasse le bord d'un trou, quelle que soit la direction.
> *Critère (extrait) : 0 chute sur 24 directions à 0,46 m/s.*

Une exigence écrite de cette façon est presque déjà un essai. Il ne manque qu'un endroit où la mettre à l'épreuve. Pousser vingt-quatre fois un prototype vers un escalier coûterait cher : c'est le rôle du simulateur. Il exécute les vrais programmes du robot, et une [campagne d'essais](campagne/RAPPORT.md) y vérifie les exigences une à une, avec une mesure, un verdict et une vidéo à chaque fois.

```
  exigence ──► conception ──► essai simulé ──► verdict
     ▲                                            │
     └───── corriger le robot, ou l'exigence ◄────┘
```

Le plus intéressant est la flèche du retour, car la simulation a changé le robot à plusieurs reprises :

- **Le coin du trou.** Les capteurs de sol étaient d'abord placés face aux roues. Devant un bord droit, c'était parfait. Mais au coin d'un trou, une roue dépassait le bord de 3 cm. Les capteurs ont été tournés de 30°, pour regarder entre les roues.
- **La carte qui glissait.** Le robot déduisait son cap de la rotation de ses roues, et sa carte finissait par se décaler. Il a reçu une centrale inertielle.
- **Le seuil trop haut.** Le robot devait franchir un ressaut de 6 mm. Il y restait bloqué quand une roue l'abordait dans l'axe. Cette fois, c'est l'exigence qui a cédé : elle est passée à 3 mm.

La dernière campagne compte 38 essais, tous conformes. Cela vaut pour le robot simulé. Le RBE garde donc la liste de ce qui reste à vérifier sur le vrai, et celle des limites déjà connues.

## 2. Un clic sur la carte

Le robot est dans le séjour. Quelqu'un clique sur la chambre. Il lui faut alors répondre à trois questions : *où suis-je ? par où passer ? à quelle vitesse rouler maintenant ?*

```
 roues + gyromètre ──► odométrie ─┐
                                  ├─► SLAM ──► carte ──► A* ──► chemin
 télémètres + capteurs de sol ────┘     │                         │
                                        └─► position ──► poursuite ou QP
                                                                  │
                            mesures brutes ──► filtre de sécurité ──► roues
```

### Où suis-je ? Le SLAM

Les yeux fermés, on peut traverser une pièce en comptant ses pas. Le robot fait de même : il additionne les petits déplacements mesurés par ses roues et prend son cap sur le gyromètre. C'est l'**odométrie**. Elle est précise sur un mètre, mais ses erreurs s'accumulent.

Il faut donc ouvrir les yeux. Huit télémètres laser, à trois faisceaux chacun, mesurent la distance des murs dans 24 directions. Avec ces mesures, le robot dessine une carte et s'y repère en même temps : c'est le **SLAM** (*Simultaneous Localization And Mapping*), écrit dans [slam.py](robot/canard/slam.py).

La carte est une grille de 24 × 24 m, en cases de 5 cm. Comme une mesure isolée peut mentir, chaque faisceau ne fait que voter. Les cases qu'il traverse sont sans doute libres, et leur score baisse ; celle où il s'arrête contient sans doute un obstacle, et son score monte. Ce score est le logarithme des chances, log(p / (1 − p)) : pour combiner des mesures, il suffit de les additionner. Une case peut aussi changer d'avis si l'on déplace une chaise. Les trous, eux, sont notés à part et ne s'effacent jamais d'eux-mêmes, car un télémètre qui regarde au-dessus d'un escalier n'y voit que du vide.

Reste à corriger la dérive. Imaginez un calque portant les murs vus pendant le dernier mètre. On le pose sur la carte, là où l'odométrie le prévoit, puis on le fait glisser et tourner un peu jusqu'à ce que les murs se superposent. Le petit mouvement nécessaire est l'erreur de l'odométrie. Le robot essaie ainsi 343 positions par pas de 4 cm et 1,2°, puis 343 autres, plus fines, autour de la meilleure. Cette technique s'appelle le ***scan matching* corrélatif**.

Deux prudences l'accompagnent. Une pénalité retient le calque près de la position prévue : dans un long couloir, les murs se ressemblent partout et ne disent pas si l'on a avancé. Et si trop peu de murs sont reconnus, le robot est en terrain nouveau et garde son odométrie. Chaque recalage lui apprend aussi l'erreur d'échelle de son gyromètre, grâce à un filtre de Kalman à une variable.

![Carte construite par le robot pendant l'essai T31](campagne/essais/T31_carte_slam/carte.png)

*L'appartement vu par le robot après 4 minutes d'exploration. Blanc : libre ; noir : obstacle ; rouge : trou ; gris : inconnu ; disque vert : le robot.*

Pour cet essai, une roue avait été volontairement rendue 1 % trop petite. Le robot est resté à 8,4 cm de sa vraie position, au pire. Une limite demeure : il ne revient jamais sur le passé. Une erreur inscrite sur la carte y reste, ce qui est acceptable dans un appartement, mais ne le serait pas dans un grand bâtiment.

### Par où passer ? A\*

Le robot sait où il est. Avant de chercher un chemin, il donne un prix à chaque case de la carte ([navigate.py](robot/canard/navigate.py)). Une case libre coûte 1. À moins de 16,5 cm d'un obstacle, elle est interdite, car le robot a un rayon de 12 cm ; un peu plus loin, elle reste permise mais plus chère, et il passe au large quand il le peut. Les abords d'un trou sont plus chers encore. L'inconnu coûte 4 : on peut s'y risquer, mais un détour connu est souvent préférable. Et à moins de 1 m d'un mur connu, il coûte 25, car c'est sans doute la suite du mur.

L'algorithme **A\*** cherche alors le chemin le moins cher. Il avance de case en case, dans 8 directions, en examinant toujours d'abord celle qui a le plus petit total :

> coût déjà payé depuis le départ + distance à vol d'oiseau jusqu'au but

Le premier terme le rend économe, le second l'attire vers le but. Comme la distance à vol d'oiseau ne surestime jamais le coût restant, le premier chemin qui atteint le but est le moins cher de la grille. Ce chemin est en escalier ; le robot le redresse en reliant directement les points éloignés, partout où la ligne droite ne coûte pas plus cher.

Le chemin n'est jamais définitif. Il est vérifié plusieurs fois par seconde sur la dernière carte, et remplacé s'il est coupé. Un chemin plus avantageux n'est adopté que s'il fait gagner au moins 3 % : sinon, le robot hésiterait sans fin entre deux portes.

### À quelle vitesse rouler ? La poursuite

Il faut maintenant suivre ce tracé, 50 fois par seconde. La méthode par défaut est celle du cycliste, qui regarde la route et non sa roue. Le robot vise un point situé **20 cm devant lui sur le chemin** et se tourne vers lui. C'est la **poursuite**, une variante du *pure pursuit*.

Si le point visé est à plus de 50° de l'avant, il tourne d'abord sur place. Ensuite, il corrige son cap en roulant : plus l'écart est grand, plus il tourne vite et moins il avance vite. À l'approche du but, sa vitesse suit v = √(2 × a × d), où d est la distance restante et a le freinage, 1 m/s² : c'est la plus grande vitesse qui permet encore de s'arrêter à temps.

Cette méthode est simple et robuste, mais elle réagit au lieu de prévoir : elle découvre le virage quand l'écart de cap apparaît.

### Et si l'on prévoyait tout ? La programmation quadratique

La seconde méthode, à choisir dans la page Réglages, calcule tout le mouvement avant de partir. A\* donne un *chemin*, par où passer ; elle en fait une *trajectoire*, avec une vitesse en chaque point ([trajectory.py](robot/canard/trajectory.py)).

Un **programme quadratique** (QP) cherche les valeurs x qui rendent un coût le plus petit possible sans franchir des limites :

$$
\min_{x} \ \tfrac{1}{2}\, x^T P x + q^T x
\qquad \text{avec} \qquad
l \le A x \le u
$$

Quand ce coût est convexe, il a la forme d'un bol. Une bille lâchée dedans finit toujours au fond, sans creux secondaire où rester coincée. Les limites sont des parois verticales posées dans le bol : la bille s'arrête au point le plus bas qu'elles laissent accessible. On décrit donc ce que l'on veut, et le solveur trouve comment le faire.

Les obstacles posent pourtant un problème. « Passer à gauche **ou** à droite de la table » donne un bol à deux creux. Canard partage donc le travail : A\* choisit le côté, puis deux QP se succèdent.

1. **La forme.** Le chemin devient une suite de points espacés d'environ 5 cm. Autour de chaque paire de points voisins, un rectangle grandit tant qu'il ne rencontre pas d'obstacle. Ces rectangles forment un couloir, dans lequel le QP déplace les points pour réduire la courbure sans trop s'éloigner du chemin.
2. **La vitesse.** Le QP cherche ensuite la plus grande vitesse en chaque point, avec le moins d'à-coups possible. Il respecte la vitesse des roues, l'accélération dans les virages, le freinage et la prudence près des trous. Son inconnue n'est pas v mais v², car l'accélération en dépend linéairement : a = ½ · d(v²)/ds.

La vitesse dépend ainsi de la position sur le chemin, et non de l'heure : si le robot est ralenti en route, son plan reste valable. Le robot suit la courbe prévue en corrigeant ses écarts de cap et de position. Si le calcul échoue, la poursuite prend le relais. Le solveur est une méthode de points intérieurs écrite avec numpy ([qp.py](robot/canard/qp.py)) ; un trajet demande 10 à 40 ms sur un PC, et reste à chronométrer sur le Raspberry Pi.

Le verdict est honnête : sur le parcours de l'essai T32, les deux méthodes mettent 27 à 28 s. Le QP sert surtout à régler la douceur des mouvements, et la poursuite reste la méthode par défaut, celle de la campagne.

### Le dernier mot

Quelle que soit la méthode, la consigne traverse un [filtre de sécurité](robot/canard/safety.py) avant d'atteindre les roues. Il ne regarde pas la carte, qui peut être fausse, mais les mesures brutes. Il freine devant un obstacle et, devant un trou, n'autorise que le recul. Le robot inscrit alors le danger sur sa carte, recule et demande un nouveau chemin. Après douze nouveaux essais sans se rapprocher du but, il renonce et dit pourquoi.

Dans l'essai T32, cinq clics ont donné cinq arrivées, à 6,9 cm au plus du point choisi.

## 3. Le monde dans lequel il apprend

Un simulateur ne vaut que par ce qu'il refuse de simplifier. Celui de Canard suit une règle : **les programmes du robot ne savent pas qu'ils sont simulés.** Le fichier `.uf2` de la carte capteurs est celui que l'on flashera. Le programme du Raspberry Pi est le même aussi, seules ses adresses de connexion changent. La frontière entre le vrai et le faux passe donc au niveau des fils :

```
 vrai firmware .uf2 ◄───UART/TCP───► vrai programme du Pi ──► navigateur
   sur RP2040 émulé                     │ Dynamixel/TCP   ▲ MJPEG
        ▲ I²C                           ▼                 │
 8 TMF8820 + 6 VL53L4CD           3 XL-330 virtuels   2 caméras virtuelles
 + gyromètre ICM-42688-P                │                 ▲
        ▲                               ▼                 │
        └──────────────── physique MuJoCo ────────────────┘
```

Il s'appuie sur quelques bibliothèques libres :

| Bibliothèque | Son rôle |
|---|---|
| [MuJoCo](https://mujoco.org) | physique, lancers de rayons des télémètres, images des caméras |
| [rp2040js](https://github.com/wokwi/rp2040js), sous Node | émulation du microcontrôleur RP2040 |
| numpy | calcul des mesures et des bruits |
| Pillow | compression JPEG des images |
| aiohttp | serveur du simulateur, comme celui du robot |
| [three.js](https://threejs.org) | vue 3D dans le navigateur, en WebGL |
| Playwright, imageio-ffmpeg | campagne : clics dans un vrai navigateur, vidéos |

### Le temps

MuJoCo avance par pas de 1 ms. Toutes les 5 ms, la [boucle principale](sim/physics.py) met à jour les moteurs, fait avancer la physique, calcule les mesures, puis laisse le RP2040 émulé rattraper exactement le même instant. Le programme du Pi, lui, tourne en temps réel, comme il le fera sur le robot.

### L'appartement et le robot

Le [décor](sim/world.py) est un appartement meublé de 60 m² : six pièces, des portes, un tapis, des barres de seuil, et trois pièges, un escalier, une douche encastrée et une trappe ouverte. Tout y est fait de boîtes et de cylindres. Les sols sont réellement percés : un robot imprudent tombe. Un second monde, un banc d'essai nu, sert aux mesures précises.

Le robot est un cylindre de 240 mm de diamètre et d'environ 2 kg, libre de glisser, de basculer et de chuter. Chaque **roue** porte 12 galets ellipsoïdaux qui tournent librement, chacun avec son propre contact au sol. Le déplacement en crabe n'est donc pas programmé : il naît du frottement, comme en vrai.

### Les moteurs

Chaque [XL-330 virtuel](sim/servos.py) répond au protocole Dynamixel 2.0 avec sa table de registres, son temps de démarrage et son chien de garde. Sa boucle de vitesse, proportionnelle et intégrale, calcule une commande. Le couple suit le modèle classique d'un moteur à courant continu : 0,52 N·m au blocage, puis de moins en moins jusqu'à 103 tr/min, auxquels s'ajoute un frottement sec de 0,03 N·m. Le courant s'en déduit, ce qui permet au robot de sentir un choc.

### Les télémètres et les capteurs de sol

Un vrai télémètre ne lance pas un trait, mais un cône de lumière. Chaque faisceau des TMF8820 est donc représenté par 9 rayons, et chaque capteur de sol VL53L4CD par 13. Chaque rayon rapporte un écho, d'autant plus fort que la surface est proche et vue de face (cos θ / d²). [Le modèle](sim/sensors.py) regroupe les échos voisins et retient le premier groupe assez fort, puis ajoute du bruit. Un pied de chaise mince ou un mur très oblique peuvent ainsi passer inaperçus, comme dans la réalité. La portée est de 4,5 m pour les télémètres.

Cette distance n'est pas donnée directement au programme. Elle est déposée dans les [registres I²C d'un composant virtuel](sim/emulator/), qui a son délai de démarrage, sa cadence et, pour le TMF8820, son propre chargeur de micrologiciel et une horloge fausse de 2 % au plus. Si le pilote envoie une mauvaise séquence au TMF8820, le composant la refuse.

### Le gyromètre

La rotation vient de la physique, puis reçoit les défauts de la fiche de l'ICM-42688-P : une échelle fausse de 0,4 %, un zéro décalé de 0,3 °/s et du bruit. C'est au robot de les découvrir.

### Les caméras

MuJoCo dessine la scène vue par les [deux caméras](sim/cameras.py), en 640 × 480, 12 fois par seconde. Le robot reçoit ces images sous forme de flux MJPEG.

### Les batteries

Les deux [batteries LiPo](sim/battery.py) se vident selon la puissance demandée. Leur tension dépend de la charge restante et baisse avec l'effort, à cause d'une résistance interne. La carte capteurs la lit sur son convertisseur analogique.

### Les pannes

Le simulateur sait aussi trahir : télémètre muet, câble débranché, moteur en surchauffe, roue usée, programme bloqué. Pour juger le résultat, il garde l'état vrai du monde (position, contacts, chutes), que le robot ne voit jamais.

### Ce qu'il ne sait pas faire

Les échanges I²C sont instantanés et le débit de l'UART n'est pas simulé. La couleur et la brillance des objets sont ignorées par les télémètres, et les vibrations par le gyromètre. Le frottement des moteurs et plusieurs consommations sont des hypothèses. Enfin, le robot simulé garde une forme de cylindre, sans cou, ni tête, ni queue : son corps définitif a été dessiné plus tard.

## 4. Un corps de canard

Quand le robot a su se déplacer, il a fallu lui donner une allure. La demande était claire : un canard cyberpunk, noir et jaune, réalisable avec une découpeuse laser, un peu d'impression 3D et de la mousse taillée à la main.

Le logiciel avait déjà fixé les règles. L'évitement d'obstacles suppose un corps de 240 mm de diamètre : tout devait y tenir. Seuls le bec et la queue dépassent, de 40 mm au plus et au-dessus de 170 mm de haut, soit la marge que le robot garde devant un mur. Aucune pièce ne devait masquer un capteur. Et à 343 mm de haut, le canard passe encore sous une table basse.

### Trois étages et un pont

![La mécanique, sans la mousse](mecanique/rendus/03_mecanique.png)

Sous les plumes, la structure est un empilement de trois plateaux de contreplaqué de 4 mm, séparés par des entretoises.

- **En bas**, ce qui est lourd et ce qui touche au sol : les trois moteurs de roue, à 120° l'un de l'autre, et la batterie de l'électronique, qui sort par une trappe à l'avant. Les six capteurs de sol y regardent entre les roues, vers l'extérieur.
- **Au milieu**, l'électronique : le Raspberry Pi, la carte capteurs, la batterie des moteurs et la couronne des huit télémètres, un tous les 45°.
- **En haut**, les deux caméras, fixées dans le poitrail pour toujours regarder vers l'avant, et le pont qui porte le cou.

### Un cou qui bouge

Quatre XL-330 de plus animent l'animal. Le premier tourne la tête de 60° de chaque côté. Le deuxième incline le cou, fait de deux flasques découpées au laser. Le troisième hoche la tête et le dernier ouvre le bec. Le pire effort de maintien ne demande que 11 % du couple de blocage, de quoi garder la pose sans chauffer. Le programme du robot ne pilote pas encore ces quatre moteurs : c'est un prochain chapitre.

### Des plumes à facettes

Le corps et la tête sont en polystyrène extrudé (XPS). Sculpter un canard à la main demande du talent ; celui-ci n'en demande pas, car il est à facettes. Chaque tranche se coupe en ligne droite entre deux gabarits imprimés à l'échelle 1. La jupe, les ailes et les palmes sont en mousse souple, la houppe et la queue en plexiglas fluorescent. L'impression 3D est réservée à ce que les autres procédés font mal, comme les supports de moteurs et de capteurs ou le bec : environ 65 g en tout. Le corps se retire d'un bloc, tenu par des aimants.

![Vue éclatée](mecanique/rendus/04_eclate.png)

Les néons sont des cordons de LED : magenta autour des ailes et sur la ligne de flottaison, cyan autour du robot, violet sous le châssis. Ils sont limités à 1,5 W pour préserver les 6 heures d'autonomie.

### Vérifier avant de découper

La même méthode vaut pour la mécanique : d'abord des exigences, puis des vérifications. Tout le canard est décrit par un programme Python, [pieces.py](mecanique/pieces.py), avec la bibliothèque de CAO build123d. Changer une cote met à jour la maquette. Un [second programme](mecanique/verifier.py) cherche alors les collisions sur la course du cou, les pièces qui masqueraient un capteur et les risques de basculement. Les plans de découpe, les pièces à imprimer et les gabarits sortent de la même source.

| Contrôle | Calculé | Limite |
|---|---|---|
| Pièces qui se heurtent, ou qui masquent un capteur | 0 | 0 |
| Masse | 2,03 kg | 2,6 kg |
| Marge au basculement en plein freinage | 23,6 mm | 20 mm au moins |
| Garde au sol | 30 mm | 25 mm au moins |
| Autonomie des moteurs, cou et néons compris | 6,8 h | 6 h au moins |

Tous les contrôles sont [conformes](mecanique/VERIFICATION.md), mais ce sont des calculs. La suite de l'histoire s'écrira à l'atelier, avec la [notice de fabrication](mecanique/README.md) : découper, coller, visser, puis poser enfin le canard sur un vrai parquet.
