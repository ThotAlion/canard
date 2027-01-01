# Campagne d'essais en simulation

Rapport produit le 2026-12-31 par `python -m campagne`. Exigences : [RBE](../docs/RBE.md).

**38 essais conformes sur 38** · tests unitaires : 65 passed in 4.30s

Ces résultats valent pour le modèle simulé. Ils ne remplacent pas les essais sur le robot réel (« E » dans le RBE), dont aucun n'a encore été fait.

## Essais

| Essai | Exigences | Verdict | Vidéo |
|---|---|---|---|
| [T01 – Translation dans 8 directions sans changer de cap](essais/T01_translation_8_directions/RESULTAT.md) | MOB-002, CTL-003 | conforme | [mp4](essais/T01_translation_8_directions/video.mp4) |
| [T02 – Rotation sur place](essais/T02_rotation_sur_place/RESULTAT.md) | MOB-003, MOB-005 | conforme | [mp4](essais/T02_rotation_sur_place/video.mp4) |
| [T03 – Vitesse de translation maximale](essais/T03_vitesse_maximale/RESULTAT.md) | INT-005, MOB-004 | conforme | [mp4](essais/T03_vitesse_maximale/video.mp4) |
| [T04 – Franchissement de ressauts sans fausse alerte](essais/T04_franchissement_ressauts/RESULTAT.md) | MOB-007, PER-008 | conforme | [mp4](essais/T04_franchissement_ressauts/video.mp4) |
| [T05 – Portée et précision des télémètres](essais/T05_portee_telemetres/RESULTAT.md) | PER-001, PER-002 | conforme | [mp4](essais/T05_portee_telemetres/video.mp4) |
| [T06 – Cadences des capteurs, de l'UART et de la commande](essais/T06_cadences/RESULTAT.md) | PER-003, PER-006, INT-004, CTL-005, SIM-007 | conforme | [mp4](essais/T06_cadences/video.mp4) |
| [T07 – Détection d'une dénivellation de 30 mm](essais/T07_denivellation_30mm/RESULTAT.md) | PER-004 | conforme | [mp4](essais/T07_denivellation_30mm/video.mp4) |
| [T08 – Arrêt au bord d'un trou sous 24 orientations](essais/T08_bord_24_directions/RESULTAT.md) | SAF-001, PER-005, SAF-003 | conforme | [mp4](essais/T08_bord_24_directions/video.mp4) |
| [T09 – Mouvements autorisés devant un trou](essais/T09_recul_devant_trou/RESULTAT.md) | SAF-002 | conforme | [mp4](essais/T09_recul_devant_trou/video.mp4) |
| [T10 – Panne d'un capteur de sol en marche](essais/T10_panne_capteur_sol/RESULTAT.md) | PER-007 | conforme | [mp4](essais/T10_panne_capteur_sol/video.mp4) |
| [T11 – Images des deux caméras](essais/T11_cameras/RESULTAT.md) | PER-009, IHM-004 | conforme | [mp4](essais/T11_cameras/video.mp4) |
| [T12 – Perte et retour d'une caméra en marche](essais/T12_perte_camera/RESULTAT.md) | PER-010 | conforme | [mp4](essais/T12_perte_camera/video.mp4) |
| [T13 – Démarrage au repos et changements de mode](essais/T13_demarrage_et_modes/RESULTAT.md) | CTL-002, CTL-001 | conforme | [mp4](essais/T13_demarrage_et_modes/video.mp4) |
| [T14 – Exploration autonome de 10 minutes](essais/T14_exploration_10_min/RESULTAT.md) | CTL-004 | conforme | [mp4](essais/T14_exploration_10_min/video.mp4) |
| [T15 – Précision de l'odométrie sur 2 m](essais/T15_odometrie/RESULTAT.md) | CTL-006 | conforme | [mp4](essais/T15_odometrie/video.mp4) |
| [T16 – Pilotage web au clavier](essais/T16_pilotage_clavier/RESULTAT.md) | IHM-001, IHM-007, IHM-002, IHM-003 | conforme | [mp4](essais/T16_pilotage_clavier/video.mp4) |
| [T17 – Arrêt devant un mur](essais/T17_arret_devant_obstacle/RESULTAT.md) | SAF-004 | conforme | [mp4](essais/T17_arret_devant_obstacle/video.mp4) |
| [T18 – Panne d'un télémètre de couronne](essais/T18_panne_telemetre_couronne/RESULTAT.md) | SAF-005 | conforme | [mp4](essais/T18_panne_telemetre_couronne/video.mp4) |
| [T19 – Arrêt sans nouvelle consigne](essais/T19_perte_de_consigne/RESULTAT.md) | SAF-006 | conforme | [mp4](essais/T19_perte_de_consigne/video.mp4) |
| [T20 – Coupure de l'UART en marche](essais/T20_perte_uart/RESULTAT.md) | SAF-007, SAF-008 | conforme | [mp4](essais/T20_perte_uart/video.mp4) |
| [T21 – Blocage puis arrêt brutal du programme du Pi](essais/T21_plantage_du_pi/RESULTAT.md) | SAF-008, SAF-009, CTL-002, INT-006 | conforme | [mp4](essais/T21_plantage_du_pi/video.mp4) |
| [T22 – Arrêt d'urgence et réarmement](essais/T22_arret_urgence/RESULTAT.md) | SAF-010 | conforme | [mp4](essais/T22_arret_urgence/video.mp4) |
| [T23 – Surchauffe et surcharge d'un moteur](essais/T23_defaut_moteur/RESULTAT.md) | SAF-011 | conforme | [mp4](essais/T23_defaut_moteur/video.mp4) |
| [T24 – Batterie moteurs faible puis vide](essais/T24_batterie_moteurs_vide/RESULTAT.md) | ENE-005, ENE-006, SAF-012 | conforme | [mp4](essais/T24_batterie_moteurs_vide/video.mp4) |
| [T25 – Batterie informatique faible puis vide](essais/T25_batterie_informatique_vide/RESULTAT.md) | ENE-005, ENE-006, ENE-007 | conforme | [mp4](essais/T25_batterie_informatique_vide/video.mp4) |
| [T26 – Autonomie des deux batteries (extrapolée)](essais/T26_autonomie/RESULTAT.md) | ENE-003, ENE-004 | conforme | [mp4](essais/T26_autonomie/video.mp4) |
| [T27 – Blocage contre un objet non vu](essais/T27_blocage_contre_objet_bas/RESULTAT.md) | SAF-014 | conforme | [mp4](essais/T27_blocage_contre_objet_bas/video.mp4) |
| [T28 – Blocage du programme de la carte capteurs](essais/T28_blocage_carte_capteurs/RESULTAT.md) | SAF-013 | conforme | [mp4](essais/T28_blocage_carte_capteurs/video.mp4) |
| [T29 – Coupure du bus des moteurs](essais/T29_coupure_bus_moteurs/RESULTAT.md) | SAF-015 | conforme | [mp4](essais/T29_coupure_bus_moteurs/video.mp4) |
| [T30 – Contre-épreuve : le simulateur détecte chutes et chocs](essais/T30_controle_du_simulateur/RESULTAT.md) | SIM-008, SIM-003 | conforme | [mp4](essais/T30_controle_du_simulateur/video.mp4) |
| [T31 – Carte et localisation (SLAM) avec une odométrie faussée](essais/T31_carte_slam/RESULTAT.md) | CTL-008, IHM-008 | conforme | [mp4](essais/T31_carte_slam/video.mp4) |
| [T32 – Destination donnée par un clic sur la carte](essais/T32_destination_au_clic/RESULTAT.md) | IHM-009, CTL-009, CTL-010, CTL-011 | conforme | [mp4](essais/T32_destination_au_clic/video.mp4) |
| [T33 – Contournement d'une fosse inconnue](essais/T33_contournement_fosse/RESULTAT.md) | CTL-009, CTL-012 | conforme | [mp4](essais/T33_contournement_fosse/video.mp4) |
| [T34 – Destination inaccessible et annulation](essais/T34_destination_inaccessible/RESULTAT.md) | CTL-012, SAF-010 | conforme | [mp4](essais/T34_destination_inaccessible/video.mp4) |
| [T35 – Passage du pilotage à l'exploration sans décalage de la carte](essais/T35_pilotage_puis_exploration/RESULTAT.md) | CTL-014 | conforme | [mp4](essais/T35_pilotage_puis_exploration/video.mp4) |
| [T36 – Panne de la centrale inertielle en marche](essais/T36_panne_centrale_inertielle/RESULTAT.md) | PER-011 | conforme | [mp4](essais/T36_panne_centrale_inertielle/video.mp4) |
| [T37 – Trajets dès le démarrage, sans faux obstacle](essais/T37_trajets_des_le_demarrage/RESULTAT.md) | CTL-009, SAF-014, CTL-008, CTL-014 | conforme | [mp4](essais/T37_trajets_des_le_demarrage/video.mp4) |
| [T38 – Arrêt au coin d'un trou](essais/T38_coin_de_trou/RESULTAT.md) | SAF-001 | conforme | [mp4](essais/T38_coin_de_trou/video.mp4) |

## Couverture des exigences

Une exigence notée « inspection » ou « essai réel » reste à vérifier par ce moyen.

| Exigence | Simulation | Test unitaire | Reste à faire |
|---|---|---|---|
| MOB-001 | – | – | inspection |
| MOB-002 | T01 conforme | – | essai réel |
| MOB-003 | T02 conforme | – | essai réel |
| MOB-004 | T03 conforme | conforme | essai réel |
| MOB-005 | T02 conforme | conforme | essai réel |
| MOB-006 | – | conforme | – |
| MOB-007 | T04 conforme | conforme | essai réel |
| MOB-008 | – | conforme | – |
| PER-001 | T05 conforme | – | inspection |
| PER-002 | T05 conforme | – | essai réel |
| PER-003 | T06 conforme | – | essai réel |
| PER-004 | T07 conforme | – | essai réel |
| PER-005 | T08 conforme | – | analyse |
| PER-006 | T06 conforme | – | essai réel |
| PER-007 | T10 conforme | – | essai réel |
| PER-008 | T04 conforme | – | essai réel |
| PER-009 | T11 conforme | – | essai réel |
| PER-010 | T12 conforme | conforme | essai réel |
| PER-011 | T36 conforme | conforme | essai réel |
| CTL-001 | T13 conforme | conforme | – |
| CTL-002 | T13 conforme, T21 conforme | conforme | – |
| CTL-003 | T01 conforme | – | essai réel |
| CTL-004 | T14 conforme | conforme | essai réel |
| CTL-005 | T06 conforme | – | essai réel |
| CTL-006 | T15 conforme | conforme | essai réel |
| CTL-008 | T31 conforme, T37 conforme | conforme | essai réel |
| CTL-009 | T32 conforme, T33 conforme, T37 conforme | conforme | essai réel |
| CTL-010 | T32 conforme | conforme | essai réel |
| CTL-011 | T32 conforme | conforme | essai réel |
| CTL-012 | T33 conforme, T34 conforme | conforme | essai réel |
| CTL-014 | T35 conforme, T37 conforme | conforme | essai réel |
| IHM-001 | T16 conforme | – | inspection |
| IHM-002 | T16 conforme | – | inspection |
| IHM-003 | T16 conforme | – | – |
| IHM-004 | T11 conforme | – | – |
| IHM-005 | – | conforme | – |
| IHM-006 | – | conforme | – |
| IHM-007 | T16 conforme | – | essai réel |
| IHM-008 | T31 conforme | conforme | – |
| IHM-009 | T32 conforme | conforme | essai réel |
| ENE-001 | – | – | inspection |
| ENE-002 | – | – | inspection |
| ENE-003 | T26 conforme | – | essai réel |
| ENE-004 | T26 conforme | – | essai réel |
| ENE-005 | T24 conforme, T25 conforme | – | essai réel |
| ENE-006 | T24 conforme, T25 conforme | – | essai réel |
| ENE-007 | T25 conforme | conforme | essai réel |
| ENE-008 | – | – | inspection |
| MEC-001 | – | – | analyse, essai réel |
| MEC-002 | – | – | analyse, essai réel |
| MEC-003 | – | – | analyse, essai réel |
| MEC-004 | – | – | analyse, essai réel |
| MEC-005 | – | – | analyse, essai réel |
| MEC-006 | – | – | inspection, essai réel |
| MEC-007 | – | – | analyse, essai réel |
| MEC-008 | – | – | essai réel, **test unitaire manquant** |
| MEC-009 | – | – | essai réel |
| MEC-010 | – | – | analyse, essai réel |
| MEC-011 | – | – | inspection |
| MEC-012 | – | – | inspection |
| MEC-013 | – | – | inspection |
| INT-001 | – | – | inspection |
| INT-002 | – | conforme | – |
| INT-003 | – | conforme | – |
| INT-004 | T06 conforme | – | essai réel |
| INT-005 | T03 conforme | conforme | – |
| INT-006 | T21 conforme | – | inspection |
| SAF-001 | T08 conforme, T38 conforme | conforme | essai réel |
| SAF-002 | T09 conforme | conforme | – |
| SAF-003 | T08 conforme | – | essai réel |
| SAF-004 | T17 conforme | conforme | essai réel |
| SAF-005 | T18 conforme | conforme | – |
| SAF-006 | T19 conforme | conforme | – |
| SAF-007 | T20 conforme | conforme | – |
| SAF-008 | T20 conforme, T21 conforme | – | essai réel |
| SAF-009 | T21 conforme | – | inspection |
| SAF-010 | T22 conforme, T34 conforme | conforme | – |
| SAF-011 | T23 conforme | conforme | – |
| SAF-012 | T24 conforme | conforme | – |
| SAF-014 | T27 conforme, T37 conforme | conforme | essai réel |
| SAF-013 | T28 conforme | – | essai réel |
| SAF-015 | T29 conforme | – | essai réel |
| SIM-001 | – | – | inspection |
| SIM-002 | – | – | inspection |
| SIM-003 | T30 conforme | – | – |
| SIM-004 | – | – | inspection |
| SIM-005 | – | – | inspection |
| SIM-006 | – | – | inspection |
| SIM-007 | T06 conforme | – | – |
| SIM-008 | T30 conforme | – | – |
