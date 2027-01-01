# Canard

Robot mobile d'intérieur à trois roues omnidirectionnelles (XL-330), Raspberry Pi 4 et carte capteurs RP2040, avec un simulateur qui exécute les deux programmes réels.

| Dossier | Contenu |
|---|---|
| [docs/RBE.md](docs/RBE.md) | Exigences du robot, à lire en premier |
| [docs/ICD_UART.md](docs/ICD_UART.md) | Protocole Raspberry Pi ↔ carte capteurs |
| [mecanique/](mecanique/) | Mécanique : maquette 3D, plans laser, pièces à imprimer, gabarits de mousse, notice de montage |
| [firmware/](firmware/) | Carte capteurs RP2040, en C avec le SDK Pico |
| [robot/](robot/) | Programme du Raspberry Pi, en Python avec aiohttp |
| [sim/](sim/) | Simulateur : physique MuJoCo, RP2040 émulé, vue WebGL |
| [campagne/](campagne/) | Campagne d'essais : un dossier et une vidéo par essai ; résultats dans [RAPPORT.md](campagne/RAPPORT.md) |
| [tests/](tests/) | Tests unitaires du programme embarqué |

## Lancer le simulateur

```powershell
.\canard
```

Cette commande lance le simulateur et le programme du robot, puis affiche les deux adresses à ouvrir dans Chrome. `Ctrl+C` arrête tout.

Si un autre programme occupe déjà les ports 8080 ou 8090 : `.\canard --port-offset 1000` (adresses en 9080 et 9090).

### Première installation

Prérequis : Python 3.12 ou plus, Node 18 ou plus, CMake, Git et `arm-none-eabi-gcc`.

```powershell
uv venv .venv
uv pip install -p .venv -r sim/requirements.txt
npm ci --prefix sim
.venv\Scripts\python firmware/build.py    # télécharge le SDK Pico et l'image des TMF8820 la première fois
```

- Vue 3D de l'appartement : <http://127.0.0.1:8090>
- Pilotage du robot, page servie par le programme du Pi : <http://127.0.0.1:8080>

Tests unitaires : `.venv\Scripts\python -m pytest tests`

## Lancer la campagne d'essais

```powershell
.venv\Scripts\python -m campagne                # tout, environ 35 min (--jobs 1 si des essais sont « non valides » : PC trop lent)
.venv\Scripts\python -m campagne T08 T17        # quelques essais
```

Chaque dossier de `campagne/essais/` contient la procédure (`essai.py`) et, après exécution, `RESULTAT.md` et `video.mp4`. L'essai de pilotage au clavier (T16) utilise Chrome ou Edge.

## Ce qui est réel dans le simulateur

```
 vrai canard_sensors.uf2 ──UART/TCP──► vrai programme `python -m canard` ──► navigateur
   sur RP2040 émulé                       │ Dynamixel/TCP        ▲ MJPEG
        ▲ I²C                             ▼                      │
 8 TMF8820 + 6 VL53L4CD            3 XL-330 virtuels       2 caméras virtuelles
 + ICM-42688-P
        └──────────────── physique MuJoCo (pas de 1 ms) ─────────┘
```

Le firmware simulé est le fichier `.uf2` à flasher. Le programme du Pi est inchangé : seuls ses ports diffèrent ([sim/robot_config.json](sim/robot_config.json)). L'horloge du RP2040 est asservie à celle de la physique ; le programme du Pi tourne en temps réel.

**Approximations à garder en tête :**
- les échanges I²C sont instantanés (au lieu de 400 kHz) et le débit de l'UART n'est pas simulé ;
- la température des moteurs est constante, et leur frottement est une hypothèse : le courant à vide du XL-330 n'est pas documenté ;
- les consommations du Raspberry Pi, des caméras et des capteurs sont des hypothèses ([sim/battery.py](sim/battery.py)) ;
- les télémètres ignorent la couleur et la brillance des surfaces ; leur portée est fixée à 4,5 m, valeur de la fiche pour du gris à 18 % sous un éclairage intérieur ;
- le gyromètre a les défauts de sa fiche (échelle fausse de 0,4 %, zéro à 0,3 °/s, bruit), sans vibrations ni effet de la température ;
- la boucle de vitesse du XL-330 est modélisée d'après sa documentation, sans mesure sur un vrai moteur.

### API du simulateur (port 8090)

| Requête | Effet |
|---|---|
| `GET /api/state` | état vrai : pose, vitesse, contacts, chute, capteurs |
| `POST /api/pose` `{"x":8.3,"y":3.1,"heading":0}` | place le robot ; `{}` = point de départ |
| `POST /api/faults` `{"dead":[0,9]}` | rend des télémètres muets ; autres défauts dans [sim/server.py](sim/server.py) |
| `POST /api/battery` `{"motor":0.05,"it":1}` | charge des batteries, de 0 à 1 |
| `POST /api/robot` `{"action":"kill"}` | arrête, suspend ou reprend le programme du Pi |
| `GET /api/events?since=0` | événements horodatés : trou mesuré, consigne, contact, chute |

### API du robot (port 8080)

| Requête | Effet |
|---|---|
| `GET /api/status`, `GET /api/info` | télémétrie, version et limites |
| `POST /api/mode` `{"mode":"teleop"}` | `idle`, `teleop` ou `explore` |
| `POST /api/goto` `{"x":1.5,"y":0}` | rejoint ce point de la carte, en mètres ; l'origine est la position de départ |
| `GET /api/map` | carte : cases de 5 cm en base64, ligne du bas d'abord (0 inconnu, 1 libre, 2 obstacle, 3 trou) |
| `POST /api/map_reset` | efface la carte ; la position actuelle devient l'origine |
| `POST /api/cmd_vel` `{"vx":0.2,"vy":0,"wz":0}` | consigne, à répéter toutes les 300 ms au plus |
| `POST /api/estop`, `/api/estop_reset`, `/api/odometry_reset` | arrêt d'urgence, réarmement, remise à zéro |
| `GET /api/settings` | réglages : valeur, bornes, défaut et explication de chacun |
| `POST /api/settings` `{"algorithm":"qp","drive_speed":0.3}` | change un ou plusieurs réglages ; tout est refusé si une valeur est invalide |
| `POST /api/settings_reset` | remet les réglages par défaut |
| `GET /ws` | télémétrie à 20 Hz ; accepte les mêmes commandes, avec un champ `type` |
| `GET /camera/left/stream`, `/camera/left/snapshot.jpg` | images (`left` ou `right`) |

### Réglages

Le bouton **Réglages** de la page de pilotage donne accès aux vitesses maximales de chaque phase, aux accélérations, au choix du chemin, à l'algorithme de trajectoire et à ses paramètres. Une infobulle explique chaque réglage.

- Un changement s'applique aussitôt, même pendant un trajet. Le tableau « Derniers trajets » donne la durée et l'algorithme de chacun, pour comparer.
- Les valeurs par défaut sont celles de la campagne d'essais. Elles reviennent à chaque redémarrage du programme : la campagne n'est donc jamais faussée par un réglage oublié.
- Un réglage ne peut pas dépasser les limites de [config.py](robot/canard/config.py) : il rend le filtre de sécurité plus prudent, jamais moins.

Pour ajouter un réglage, il suffit de le décrire dans [settings.py](robot/canard/settings.py) : la page et l'API le prennent en compte.

## Carte, localisation et trajets : comment ça marche

Quand on clique sur la carte, le robot doit répondre à trois questions :

1. **Où suis-je, et à quoi ressemble l'appartement ?** C'est le SLAM (*Simultaneous Localization And Mapping*, localisation et cartographie simultanées) : [slam.py](robot/canard/slam.py).
2. **Par où passer ?** C'est la planification, avec l'algorithme A\* : [navigate.py](robot/canard/navigate.py).
3. **Quelle vitesse demander aux roues maintenant ?** C'est le suivi de trajet, contrôlé en dernier par le filtre de sécurité : [navigate.py](robot/canard/navigate.py) et [safety.py](robot/canard/safety.py).

```
 codeurs des roues ─┐
 gyromètre ─────────┴► odométrie ──┐
                                   ├─► SLAM ──► carte ──► A* ──► trajet
 8 télémètres ─────────────────────┤     │                          │
 6 capteurs de sol ────────────────┘     └──► pose ──► suivi ◄──────┘
                                                         │
                         télémètres, capteurs de sol ──► filtre de sécurité ──► roues
```

Le suivi et la sécurité tournent à 50 Hz. La carte et A\*, plus lents, ont leur propre fil d'exécution ([mapping.py](robot/canard/mapping.py)), pour ne jamais retarder un arrêt.

### Les capteurs utilisés

| Capteur | Ce qu'il apporte | Cadence | Sa faiblesse |
|---|---|---|---|
| Codeurs des 3 moteurs XL-330 | distance parcourue | lus à 50 Hz | glissement, rayon de roue mal connu : l'erreur grandit avec la distance |
| Gyromètre de l'ICM-42688-P (axe vertical) | rotation du robot | 200 Hz | zéro qui dérive, échelle fausse de 0,5 % au plus |
| 8 télémètres TMF8820, soit 24 faisceaux | distance aux murs et aux meubles | environ 30 Hz | faisceaux larges de 11°, 12° sans mesure entre deux télémètres |
| 6 capteurs de sol VL53L4CD | trous et marches | environ 65 Hz | ne voient qu'un point, à 19 cm du centre du robot |
| Courant des moteurs | choc contre un objet non vu | 50 Hz | il faut toucher l'objet pour le connaître |

Les deux caméras ne servent pas à se repérer, et l'accéléromètre de la centrale inertielle est éteint.

Ces capteurs se complètent. Les roues et le gyromètre donnent un mouvement précis à court terme, mais leurs erreurs s'accumulent. Les télémètres sont moins fins, mais ils mesurent des murs qui ne bougent pas : ils permettent de corriger cette dérive.

### Étape 1 : l'odométrie, avancer les yeux fermés

La **pose** du robot est sa position et son cap : (x, y, cap). L'origine est l'endroit où il se trouvait au démarrage du programme, ou quand on a effacé la carte.

À chaque cycle, le programme calcule le petit déplacement du robot à partir de la rotation des trois roues, puis l'ajoute à la pose précédente ([drive.py](robot/canard/drive.py)). Le cap vient du gyromètre, plus fiable que des roues qui peuvent glisser. Si le gyromètre tombe en panne, le cap est calculé à partir des roues.

Deux défauts du gyromètre sont corrigés automatiquement :

- **Le zéro.** Même immobile, un gyromètre indique une petite rotation. Le robot la mesure à chaque arrêt d'au moins 0,6 s et la soustrait ensuite ([gyro.py](robot/canard/gyro.py)).
- **L'échelle.** Une erreur de 0,5 % fait presque 2° par tour. Le SLAM l'estime peu à peu en comparant la rotation annoncée à celle que montrent les murs (filtre de Kalman à une variable).

### Étape 2 : la carte, une grille de probabilités

La carte est une **grille d'occupation** : un carré de 24 × 24 m découpé en cases de 5 cm, avec le point de départ au centre.

Une mesure isolée peut être fausse. Chaque case contient donc un score de confiance, et chaque faisceau y ajoute un petit vote :

- les cases **traversées** par le faisceau sont sans doute libres : leur score baisse ;
- la case **au bout** du faisceau contient sans doute un obstacle : son score monte, d'autant moins que l'obstacle est loin, car le faisceau s'élargit.

```
 robot ●· · · · · · · · · █        · score en baisse (libre)
         faisceau          écho    █ score en hausse (obstacle)
```

| Score de la case | État affiché |
|---|---|
| supérieur à 0,8 | obstacle |
| inférieur à −0,3 | libre |
| entre les deux | inconnu |

Ce score est le **logarithme des chances**, log(p / (1 − p)), où p est la probabilité que la case soit occupée. Son intérêt : pour combiner des mesures, il suffit d'additionner. Un score de 0 signifie « aucune idée » (50 %), et 0,8 environ 69 % de chances d'être occupé. Le score est borné à ± 6 : une case peut ainsi changer d'avis si on déplace un meuble.

Quelques précautions évitent les erreurs grossières :

- chaque faisceau est tracé comme trois rayons (−4°, 0°, +4°), pour tenir compte de sa largeur ;
- un écho à plus de 3,5 m ne place pas d'obstacle, car sa position est trop floue ;
- sans écho, seuls les premiers 1,2 m sont considérés comme libres : un mur vu de biais ou un objet sombre peut ne rien renvoyer ;
- les mesures prises à plus de 1 rad/s sont ignorées : le moindre retard y décalerait les murs.

Les **trous** et les **chocs** sont notés à part et ne sont effacés qu'avec la carte : un télémètre qui voit « libre » au-dessus d'un trou ne doit pas le faire disparaître.

![Carte construite pendant l'essai T31](campagne/essais/T31_carte_slam/carte.png)

*Carte de l'appartement simulé après 4 min d'exploration (essai T31). Blanc : libre ; noir : obstacle ; rouge : trou ; gris : inconnu ; disque vert : le robot.*

### Étape 3 : le recalage, corriger la dérive

Imaginez un calque sur lequel on a dessiné les murs vus pendant le dernier mètre. On le pose sur la carte, à l'endroit prévu par l'odométrie, puis on le fait glisser et tourner un peu jusqu'à ce que les murs se superposent. Le petit mouvement nécessaire est l'erreur de l'odométrie.

Cette technique s'appelle le ***scan matching* corrélatif**. En détail :

1. **Accumuler.** 24 faisceaux ne suffisent pas à reconnaître un lieu. Le robot regroupe donc les mesures d'environ 1 m de trajet (une « fenêtre » ; les rotations comptent aussi). Il ne garde pour le recalage que les échos à moins de 2 m, les plus nets.
2. **Rendre les murs flous.** Un point posé sur un mur connu vaut 1, et de moins en moins jusqu'à 3 cases de distance. On sait ainsi si l'on s'approche de la bonne position.
3. **Essayer.** Le programme teste 343 positions (7 en x × 7 en y × 7 angles) par pas de 4 cm et 1,2°, puis 343 autres autour de la meilleure, par pas de 1,5 cm et 0,4°.
4. **Choisir.** La meilleure position est celle où les points tombent le mieux sur les murs, avec une pénalité si elle s'éloigne de l'odométrie. Cette pénalité est utile dans un long couloir : les murs y sont identiques partout et ne disent pas si l'on a avancé.
5. **Douter.** Si trop peu de points tombent sur des murs connus, le robot découvre une zone nouvelle : il garde l'odométrie.
6. **Dessiner.** La fenêtre, recalée ou non, est ajoutée à la carte.

**Limite principale :** le robot ne revient jamais sur le passé. Si une fenêtre est mal placée, l'erreur reste dans la carte. C'est acceptable dans un appartement, pas dans un grand bâtiment. La carte est aussi perdue à l'arrêt du programme.

### Étape 4 : choisir un chemin avec A\*

**D'abord, donner un prix à chaque case.** Le programme transforme la carte en carte de coûts, où traverser une case libre coûte 1 :

| Case | Coût | Raison |
|---|---|---|
| à moins de 16,5 cm d'un obstacle | interdite | le robot a un rayon de 12 cm |
| à moins de 22,4 cm d'un trou | interdite | plus près, les capteurs de sol le verraient et feraient reculer le robot |
| à moins de 25 ou 35 cm d'un obstacle ou d'un trou | × 2,1 ou × 1,3 | passer au large quand c'est possible |
| à moins de 35 cm d'un trou | × 3 de plus | un trou n'est connu que là où un capteur l'a vu |
| inconnue | 4 | permise, mais un détour connu est préféré |
| inconnue, à moins de 1 m d'un mur connu | 25 | c'est sans doute la suite du mur |

Comme les obstacles sont grossis de la taille du robot, on peut ensuite raisonner comme si celui-ci était un simple point.

**Ensuite, chercher le chemin le moins cher.** A\* explore les cases de proche en proche, dans 8 directions. Il examine toujours en premier la case qui a le plus petit total :

> coût déjà payé depuis le départ + distance à vol d'oiseau jusqu'au but

Le second terme oriente la recherche vers le but au lieu de l'étendre dans toutes les directions. Comme il ne surestime jamais le coût restant, le premier chemin trouvé jusqu'au but est le moins cher sur la grille.

**Enfin, redresser le chemin.** Sur une grille, A\* produit des escaliers. Le programme relie directement les points éloignés chaque fois que la ligne droite ne coûte pas plus cher (à 1 % près).

Si le point cliqué est dans une zone interdite, le but est déplacé vers la case permise la plus proche, à 30 cm au plus ; au-delà, la destination est refusée.

**Le trajet reste à jour.** Il est revérifié environ toutes les 0,4 s avec la dernière carte, et remplacé s'il est coupé. Une solution plus courte est cherchée chaque seconde, mais adoptée seulement si elle fait gagner au moins 3 %, rotation comprise : sinon, le robot hésiterait entre deux chemins équivalents.

### Étape 5 : suivre le chemin

Le robot vise un point situé **20 cm devant lui sur le trajet**, comme un cycliste qui regarde la route et non sa roue. Cette méthode est proche du *pure pursuit* (poursuite pure). Un second algorithme, la [programmation quadratique](#la-programmation-quadratique-pour-générer-des-trajectoires), peut être choisi dans les réglages. Les valeurs ci-dessous sont celles par défaut.

1. **Tourner.** Si le point visé est à plus de 50° de l'avant, le robot tourne sur place jusqu'à moins de 12°.
2. **Avancer.** Il corrige son cap en roulant : plus l'écart est grand, plus il tourne vite et moins il avance vite.
3. **Freiner.** À l'approche du but, la vitesse suit v = √(2 × a × d), où d est la distance restante et a = 1 m/s² : c'est la plus grande vitesse qui permet encore de s'arrêter à temps. Près d'un trou, elle est limitée à 0,15 m/s.
4. **S'arrêter.** Le but est atteint à moins de 4 cm. S'il l'a légèrement dépassé, le robot se décale lentement, sans se retourner.

Ses roues omnidirectionnelles permettraient au robot de rouler de côté, mais il avance tête en avant : c'est une exigence (CTL-010).

**Le filtre de sécurité a toujours le dernier mot.** Il ne regarde pas la carte, qui peut être fausse, mais les mesures brutes. Il freine devant un obstacle et n'autorise qu'un recul franc devant un trou.

**Quand ça se passe mal :**

| Situation | Réaction |
|---|---|
| trou détecté | inscription sur la carte, recul, nouveau trajet |
| choc contre un objet non vu (courant moteur élevé pendant 0,3 s) | inscription sur la carte, recul, nouveau trajet |
| immobile depuis 1,5 s | nouveau trajet |
| aucun passage, 12 nouveaux essais sans se rapprocher du but, ou plus de 3 fois la longueur prévue + 6 m parcourus | abandon, avec un message |

### Résultats mesurés

En simulation seulement ; rien n'a encore été mesuré sur un vrai robot.

| Essai | Résultat |
|---|---|
| [T31](campagne/essais/T31_carte_slam/RESULTAT.md) : 4 min d'exploration avec une roue 1 % trop petite | position juste à 8,4 cm et 1,8° près au pire ; 99,5 % des cases « obstacle » à 15 cm au plus d'un obstacle réel |
| [T32](campagne/essais/T32_destination_au_clic/RESULTAT.md) : 5 clics sur la carte | 5 arrivées, à 6,9 cm au plus du point ; durée égale à 1,19 fois le temps idéal |
| [T33](campagne/essais/T33_contournement_fosse/RESULTAT.md) : fosse inconnue sur le chemin | contournée sans chute, après 10 détections suivies d'un recul |

### Les autres techniques

Aucune méthode n'est la meilleure partout. Celles de Canard ont été retenues parce qu'elles sont simples et suffisent pour un appartement avec 24 faisceaux.

**Se localiser et cartographier**

| Technique | Idée | Par rapport à Canard |
|---|---|---|
| Filtre de Kalman étendu (EKF) | suivre la pose et son incertitude, à l'aide de repères reconnaissables | léger, mais il faut savoir identifier les repères |
| Filtre à particules (AMCL, GMapping) | entretenir des centaines d'hypothèses de pose et éliminer les moins plausibles | peut retrouver sa position sur une carte connue, ce que Canard ne sait pas faire ; plus de calcul |
| ICP | associer chaque point mesuré au plus proche point connu, recaler, recommencer | précis avec un lidar dense ; peut se tromper si le départ est mauvais |
| SLAM par graphe (Cartographer, SLAM Toolbox) | garder toutes les anciennes poses et les corriger ensemble quand on reconnaît un lieu (« fermeture de boucle ») | supprime la limite principale de Canard ; l'évolution naturelle avec un lidar tournant |
| SLAM visuel (ORB-SLAM) | suivre des points remarquables dans les images | utiliserait les caméras ; sensible à la lumière et aux murs unis |

**Choisir un chemin**

| Technique | Idée | Par rapport à Canard |
|---|---|---|
| Dijkstra | A\* sans l'estimation du reste à parcourir | même résultat, plus de cases explorées |
| Theta\* | A\* qui teste les lignes droites pendant la recherche | évite l'étape de redressement |
| D\* Lite | réparer l'ancien chemin au lieu de tout recalculer | utile sur une grande carte qui change souvent |
| RRT\*, PRM | relier des positions tirées au hasard | fait pour les bras robotisés et leurs nombreux axes ; chemins irréguliers en 2D |
| Champs de potentiel | le but attire, les obstacles repoussent | très simple, mais reste coincé dans un cul-de-sac |

**Suivre le chemin**

| Technique | Idée | Par rapport à Canard |
|---|---|---|
| DWA | simuler plusieurs vitesses possibles et garder la meilleure | évite des obstacles mobiles ; ne voit qu'à court terme |
| TEB | déformer le trajet comme un élastique, en tenant compte du temps | trajets rapides et souples ; réglage délicat |
| MPC | optimiser les prochaines secondes, appliquer le premier instant, recommencer | anticipe les virages et respecte les limites ; souvent résolu par programmation quadratique |

### La programmation quadratique pour générer des trajectoires

Cette technique est **proposée en option dans Canard**, à la place de la poursuite de l'étape 5. Elle est très répandue : drones, véhicules autonomes, robots marcheurs.

#### Chemin ou trajectoire ?

A\* donne un **chemin** : par où passer. Une **trajectoire** précise aussi *quand* : position, vitesse et accélération à chaque instant. La poursuite n'en calcule pas ; elle choisit la vitesse à chaque cycle, avec les règles de l'étape 5. La programmation quadratique, elle, calcule tout le mouvement à l'avance.

#### Le principe

Un programme quadratique (QP, *quadratic program*) cherche les valeurs qui rendent un coût le plus petit possible, sans violer des limites :

$$
\min_{x} \ \tfrac{1}{2}\, x^T P x + q^T x
\qquad \text{avec} \qquad
l \le A x \le u
$$

- **x** : ce que l'on cherche, par exemple la vitesse à chaque instant ;
- **le coût** (P et q) : ce que l'on veut éviter, par exemple les à-coups. Il est *quadratique* : il contient des carrés ;
- **les contraintes** (A, l et u) : les limites à respecter. Elles sont *linéaires* : des sommes pondérées, sans carrés ni produits entre inconnues.

Pourquoi cette forme ? Si le coût est **convexe** (P semi-définie positive), il a la forme d'un bol. Une bille lâchée dans un bol finit toujours au fond : il n'y a pas de creux secondaire où rester coincé. Le solveur trouve donc la meilleure solution, ou prouve qu'aucune ne respecte les limites. Les contraintes sont comme des parois verticales posées dans le bol : la bille s'arrête au point le plus bas qu'elles laissent accessible.

#### Un exemple : avancer de 1 m en 3 s

Le robot part arrêté, finit arrêté, et doit rouler le plus doucement possible. On découpe les 3 s en N petits pas de durée Δt ; les inconnues sont les vitesses v₀ … v_N.

| En français | En mathématiques |
|---|---|
| accélérer le moins possible | minimiser Σ ((vₖ₊₁ − vₖ) / Δt)² · Δt |
| partir et finir arrêté | v₀ = 0 et v_N = 0 |
| parcourir 1 m | Σ vₖ · Δt = 1 |
| respecter la vitesse maximale | vₖ ≤ 0,46 m/s |

Le coût ne contient que des carrés et les contraintes sont linéaires : c'est bien un QP. Voici sa solution, calculée avec N = 300 :

| | Sans limite de vitesse | Avec la limite de 0,46 m/s |
|---|---|---|
| Forme de la vitesse | parabole | montée, palier d'environ 0,5 s, descente |
| Vitesse maximale | 0,50 m/s | 0,46 m/s |
| Accélération maximale | 0,66 m/s² | 0,74 m/s² |

```
 vitesse                                     vitesse
 0,50 ┤       .-'''-.                        0,46 ┤     .--------.      ← palier
      │    .'         '.                          │   .'          '.
      │  .'             '.                        │  /              \
    0 ┼─'─────────────────'─► temps             0 ┼─'────────────────'─► temps
      0                   3 s                     0                  3 s
```

Personne n'a programmé le palier : il apparaît de lui-même, parce que c'est la façon la plus douce de respecter la limite. Le robot accélère un peu plus au début pour compenser. C'est tout l'intérêt de la méthode : **on décrit ce que l'on veut, pas comment le faire.**

Si l'on demandait le même trajet en 2 s, le solveur répondrait que c'est impossible : même à 0,46 m/s du début à la fin, il faut 2,2 s.

#### Les usages courants

- **Minimum jerk et minimum snap.** La trajectoire est une suite de polynômes, dont le QP choisit les coefficients. On minimise la variation de l'accélération (*jerk*) ou la variation du jerk (*snap*). Le minimum snap est un classique des drones, dont les moteurs doivent suivre ces variations.
- **Lisser un chemin A\*.** Les points du chemin peuvent bouger un peu ; le QP réduit les angles sans sortir de la zone libre.
- **Commande prédictive (MPC).** À chaque cycle, on résout un QP sur les prochaines secondes, on applique seulement le premier instant, puis on recommence avec les nouvelles mesures.
- **Filtre de sécurité.** On cherche la consigne la plus proche de celle demandée qui respecte les limites de sécurité.

#### La difficulté : les obstacles

« Rester à droite **ou** à gauche de la table » n'est pas une contrainte linéaire. Le milieu entre deux bonnes solutions, une de chaque côté, passe à travers la table : le problème n'est plus convexe, et le bol a maintenant deux creux.

La solution habituelle consiste à combiner deux méthodes :

1. A\* choisit le côté ;
2. on construit autour de son chemin un **couloir**, une suite de zones convexes sans obstacle (des rectangles, par exemple) ;
3. le QP calcule la meilleure trajectoire dans ce couloir. « Être dans ce rectangle » est une contrainte linéaire.

```
┌────────────────────────────┐
│ départ ●───────────╮       │  zone 1
└───────────────────┬│───────┤
      ▓▓▓▓▓▓▓▓▓     ││       │
      ▓ table ▓     ││       │  zone 2
      ▓▓▓▓▓▓▓▓▓     │╰─► but │
                    └────────┘
```

Le QP ne remplace donc pas A\* : il le complète.

Deux autres points demandent de l'attention :

- **La durée.** Elle doit être fixée avant la résolution, car la rendre inconnue casse la forme quadratique. On l'ajuste en général dans une boucle extérieure.
- **L'orientation.** Passer du repère du robot à celui de la carte fait intervenir le sinus et le cosinus du cap, qui ne sont pas linéaires. On fixe donc le cap à l'avance, ou on fait une approximation autour du trajet précédent.

#### Comment Canard l'utilise

Le QP se choisit dans la page **Réglages**. L'algorithme par défaut reste la poursuite, celui de la campagne d'essais. Dans les deux cas, A\* choisit d'abord le chemin et le filtre de sécurité garde le dernier mot. Deux QP se suivent ([trajectory.py](robot/canard/trajectory.py)) :

1. **La forme.** Le chemin est découpé en points espacés d'environ 5 cm. Autour de chaque paire de points voisins, le programme agrandit un rectangle tant qu'il ne contient que des cases permises : c'est le couloir. Le QP déplace les points dans leurs rectangles pour réduire la courbure, sans trop s'éloigner du chemin.
2. **La vitesse.** Le QP cherche la plus grande vitesse en chaque point, avec le moins d'à-coups possible. Ses limites : la vitesse des roues, l'accélération dans les virages, le freinage, la proximité d'un trou.

Les deux difficultés signalées plus haut sont contournées ainsi :

- **La durée** n'a pas à être fixée : la vitesse est calculée en fonction de la distance parcourue, et non du temps. Si le filtre de sécurité ralentit le robot, la trajectoire reste valable. L'inconnue est v², car l'accélération en dépend linéairement : a = ½ · d(v²)/ds.
- **L'orientation** n'est pas une inconnue : le robot roule tête en avant, donc son cap est la direction du chemin.

Le robot suit ensuite la trajectoire : il tourne à la vitesse prévue par la courbure, et corrige ses écarts de cap et de position.

| | Poursuite | QP |
|---|---|---|
| Virages | ralentit quand l'écart de cap apparaît | arrondit, et ralentit à l'avance |
| Limites des moteurs | consigne réduite après coup | prises en compte dès le calcul |
| Calcul | quelques opérations par cycle | 10 à 40 ms par trajet sur un PC, dans le fil de la carte ; pas encore mesuré sur le Raspberry Pi |
| Si le calcul échoue | – | la poursuite prend le relais |

**Le gain de temps est faible.** Sur le parcours de l'essai T32, rejoué dans le simulateur hors campagne, les deux algorithmes mettent 27 à 28 s. Dans un calcul simplifié avec un virage à contourner, le QP gagne 6 %. Son intérêt est surtout de pouvoir régler la douceur des mouvements.

Le solveur ([qp.py](robot/canard/qp.py)) est une méthode de points intérieurs écrite avec numpy, pour ne rien ajouter à installer sur le robot. Les tests unitaires vérifient qu'il retrouve l'exemple ci-dessus. Pour des problèmes plus gros, [OSQP](https://osqp.org) est un solveur libre adapté.

## Installer sur le robot

**Carte capteurs.** Maintenir BOOTSEL et copier `firmware/build/canard_sensors.uf2`. Le brochage est dans [firmware/src/board.h](firmware/src/board.h). `MOTOR_EN` (GP22) doit commander un interrupteur de puissance avec une résistance de rappel à la masse. Les tensions des batteries arrivent sur GP26 (moteurs) et GP27 (informatique) par des ponts diviseurs 40 kΩ / 10 kΩ.

**Alimentation.** LiPo 2S 5 000 mAh et régulateur 5 V pour les moteurs ; LiPo 3S 8 000 mAh et régulateur 5 V pour le reste. Les XL-330 n'acceptent pas plus de 6 V : ne jamais les brancher directement sur la batterie. Prévoir fusibles et coupure basse tension.

**Raspberry Pi.**
- UART vers la carte capteurs : `/dev/ttyAMA0`, à libérer du Bluetooth (`dtoverlay=disable-bt`).
- Second UART pour les XL-330 (`dtoverlay=uart3`), avec un circuit semi-duplex et une adaptation de niveau. Le nom du port dépend de la version du système : à vérifier et à régler avec `--config`.
- Régler les identifiants des XL-330 à 1, 2 et 3 (roues à 60°, 180° et 300°), 4 à 7 (rotation du cou, inclinaison du cou, tête, bec) et leur débit à 1 Mbit/s. Le programme ne pilote pas encore les moteurs 4 à 7.
- Installer `v4l-utils` pour les caméras USB, puis `robot/requirements.txt`.
- Service : [robot/deploy/canard.service](robot/deploy/canard.service).

**Centrale inertielle.** Aucun étalonnage à lancer : le robot mesure le zéro du gyromètre à chaque arrêt d'au moins 0,6 s. Au premier départ, il attend de l'avoir mesuré : 1,5 s au plus. Si l'on déplace le robot à la main (ou dans la vue 3D du simulateur), cliquer sur « Effacer la carte ».

**Télémètres.** Vérifier sur la page de pilotage qu'un objet passé devant un télémètre, de gauche à droite, se déplace dans le même sens sur le radar ; sinon, inverser l'ordre des faisceaux (`ring_angles` dans [robot/canard/config.py](robot/canard/config.py)).

L'API n'a pas d'authentification : réseau de confiance uniquement.

## Origine du code tiers

- `sim/emulator/bootrom.mjs` : ROM de démarrage du RP2040, Raspberry Pi (BSD-3-Clause), reprise de rp2040js.
- Séquences d'initialisation de `firmware/src/vl53.c` : pilotes Ultra Lite Driver de STMicroelectronics (BSD-3-Clause).
- Micrologiciel des TMF8820 : ams OSRAM, tous droits réservés, utilisable seulement avec ses capteurs. Il n'est pas inclus ici : `firmware/build.py` le télécharge depuis la bibliothèque SparkFun, à une version fixée et vérifiée. Le `.uf2` compilé le contient : ne pas le diffuser sans vérifier la licence.
