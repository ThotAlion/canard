# Utiliser Canard

Installation, lancement, essais, API et mise en service. Pour comprendre le projet, lire le [README](../README.md).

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

## API et réglages

### API du simulateur (port 8090)

| Requête | Effet |
|---|---|
| `GET /api/state` | état vrai : pose, vitesse, contacts, chute, capteurs |
| `POST /api/pose` `{"x":8.3,"y":3.1,"heading":0}` | place le robot ; `{}` = point de départ |
| `POST /api/faults` `{"dead":[0,9]}` | rend des télémètres muets ; autres défauts dans [sim/server.py](../sim/server.py) |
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
- Un réglage ne peut pas dépasser les limites de [config.py](../robot/canard/config.py) : il rend le filtre de sécurité plus prudent, jamais moins.

Pour ajouter un réglage, il suffit de le décrire dans [settings.py](../robot/canard/settings.py) : la page et l'API le prennent en compte.

## Installer sur le robot

**Carte capteurs.** Maintenir BOOTSEL et copier `firmware/build/canard_sensors.uf2`. Le brochage est dans [firmware/src/board.h](../firmware/src/board.h). `MOTOR_EN` (GP22) doit commander un interrupteur de puissance avec une résistance de rappel à la masse. Les tensions des batteries arrivent sur GP26 (moteurs) et GP27 (informatique) par des ponts diviseurs 40 kΩ / 10 kΩ.

**Alimentation.** LiPo 2S 5 000 mAh et régulateur 5 V pour les moteurs ; LiPo 3S 8 000 mAh et régulateur 5 V pour le reste. Les XL-330 n'acceptent pas plus de 6 V : ne jamais les brancher directement sur la batterie. Prévoir fusibles et coupure basse tension.

**Raspberry Pi.**
- UART vers la carte capteurs : `/dev/ttyAMA0`, à libérer du Bluetooth (`dtoverlay=disable-bt`).
- Second UART pour les XL-330 (`dtoverlay=uart3`), avec un circuit semi-duplex et une adaptation de niveau. Le nom du port dépend de la version du système : à vérifier et à régler avec `--config`.
- Régler les identifiants des XL-330 à 1, 2 et 3 (roues à 60°, 180° et 300°), 4 à 7 (rotation du cou, inclinaison du cou, tête, bec) et leur débit à 1 Mbit/s. Le programme ne pilote pas encore les moteurs 4 à 7.
- Installer `v4l-utils` pour les caméras USB, puis `robot/requirements.txt`.
- Service : [robot/deploy/canard.service](../robot/deploy/canard.service).

**Centrale inertielle.** Aucun étalonnage à lancer : le robot mesure le zéro du gyromètre à chaque arrêt d'au moins 0,6 s. Au premier départ, il attend de l'avoir mesuré : 1,5 s au plus. Si l'on déplace le robot à la main (ou dans la vue 3D du simulateur), cliquer sur « Effacer la carte ».

**Télémètres.** Vérifier sur la page de pilotage qu'un objet passé devant un télémètre, de gauche à droite, se déplace dans le même sens sur le radar ; sinon, inverser l'ordre des faisceaux (`ring_angles` dans [robot/canard/config.py](../robot/canard/config.py)).

L'API n'a pas d'authentification : réseau de confiance uniquement.

## Origine du code tiers

- `sim/emulator/bootrom.mjs` : ROM de démarrage du RP2040, Raspberry Pi (BSD-3-Clause), reprise de rp2040js.
- Séquences d'initialisation de `firmware/src/vl53.c` : pilotes Ultra Lite Driver de STMicroelectronics (BSD-3-Clause).
- Micrologiciel des TMF8820 : ams OSRAM, tous droits réservés, utilisable seulement avec ses capteurs. Il n'est pas inclus ici : `firmware/build.py` le télécharge depuis la bibliothèque SparkFun, à une version fixée et vérifiée. Le `.uf2` compilé le contient : ne pas le diffuser sans vérifier la licence.
