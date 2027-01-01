# Interface UART : Raspberry Pi ↔ carte capteurs

460 800 bauds, 8N1, 3,3 V, sans contrôle de flux. Entiers en petit-boutiste.

## Trame

| Octets | Champ | Contenu |
|---|---|---|
| 0–1 | synchro | `A5 5A` |
| 2 | type | voir plus bas |
| 3 | seq | compteur modulo 256, propre à chaque sens |
| 4 | len | taille de la charge utile, 0 à 128 |
| 5… | charge utile | `len` octets |
| fin | crc | CRC-16/CCITT-FALSE (poly `1021`, init `FFFF`) sur type, seq, len et charge utile |

## Carte capteurs → Raspberry Pi

### `01` SENSORS : 50 Hz, et immédiatement à l'apparition d'un trou (108 octets, firmware 0.3)

| Décalage | Type | Champ |
|---|---|---|
| 0 | u32 | temps depuis le démarrage, ms |
| 4 | u16 | défauts : bit 0–7 couronne, bit 8–13 sol |
| 6 | u8 | état : bit 0 `MOTOR_EN` actif, bit 1 battement de cœur valide, bit 2 initialisation terminée, bit 3 centrale inertielle en service |
| 7 | u8 | trous : bit *i* = capteur de sol *i* |
| 8 | i32 | angle de rotation cumulé depuis le démarrage, millidegrés, positif vers la gauche ; zéro du gyromètre non corrigé |
| 12 | i16 | vitesse de rotation, 0,1 °/s |
| 14 | 24 × (u16 mm, u8 statut) | couronne : pour chaque télémètre *i* (à *i* × 45°), faisceaux de gauche (+11°), du milieu et de droite (−11°) |
| 86 | 6 × (u16 mm, u8 statut) | sol, capteur *i* à 30° + *i* × 60° |
| 104 | u16 | tension de la batterie moteurs, mV |
| 106 | u16 | tension de la batterie informatique, mV |

Statuts : `0` mesure valide ; `1`–`13` pas de cible, signal faible… (`2` pour la couronne, codes du pilote ST pour le sol) ; `255` capteur en défaut ou sans mesure récente.

### `02` INFO : au démarrage et sur demande (5 octets)

version majeure, mineure, corrective, nombre de ToF de couronne, nombre de ToF de sol.

## Raspberry Pi → carte capteurs

### `81` HEARTBEAT : 50 Hz (1 octet)

Bit 0 : demande d'alimentation des moteurs. `MOTOR_EN` est actif seulement si ce bit vaut 1, si la dernière trame valide a moins de 250 ms et si l'initialisation est terminée.

### `82` GET_INFO : sans charge utile
