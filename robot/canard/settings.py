"""Réglages modifiables en marche depuis la page web. Les valeurs par défaut sont celles de la campagne d'essais.

Les limites de sécurité restent dans config.Limits : un réglage peut rendre le robot plus prudent, jamais moins.
Les réglages vivent en mémoire : un redémarrage du programme remet les valeurs par défaut.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .config import Limits

PURSUIT, QP = "pursuit", "qp"


@dataclass(frozen=True)
class Param:
    key: str
    label: str
    unit: str
    # Un nom renvoie à la limite correspondante de config.Limits.
    default: float | str
    low: float | str
    high: float | str
    step: float
    help: str


@dataclass(frozen=True)
class Option:
    value: str
    label: str
    help: str


@dataclass(frozen=True)
class Choice:
    key: str
    label: str
    default: str
    options: tuple[Option, ...]
    help: str


@dataclass(frozen=True)
class Group:
    title: str
    help: str
    items: tuple[Param | Choice, ...]
    algorithm: str | None = None  # groupe utile seulement avec cet algorithme


GROUPS = (
    Group("Vitesses : pilotage manuel", "Vitesses demandées par la manette, les boutons et le clavier de cette page.", (
        Param("teleop_speed", "Déplacement", "m/s", "max_linear", 0.05, "max_linear", 0.01,
              "Vitesse obtenue avec une touche enfoncée ou la manette poussée à fond. De côté et en arrière, "
              "le robot reste limité à 0,40 m/s. Baisser pour manœuvrer finement."),
        Param("teleop_turn", "Rotation sur place", "rad/s", 2.2, 0.3, "max_angular", 0.1,
              "Vitesse de rotation au clavier et avec les boutons Gauche et Droite. 2,2 rad/s font un tour en 3 s environ. "
              "Au-delà de 1 rad/s, les mesures ne servent plus à dessiner la carte."),
    )),
    Group("Vitesses : exploration", "Vitesses du mode Exploration, où le robot se promène seul.", (
        Param("explore_speed", "Avance", "m/s", 0.20, 0.08, "max_linear", 0.01,
              "Vitesse en ligne droite. Plus vite, la carte se construit plus tôt, mais un choc avec un objet bas, "
              "invisible pour les télémètres, est plus fort."),
        Param("explore_turn", "Rotation", "rad/s", 1.2, 0.5, "max_angular", 0.1,
              "Vitesse de rotation quand le robot change de direction. Au-delà de 1 rad/s, les mesures prises en tournant "
              "ne servent plus à dessiner la carte."),
        Param("explore_front", "Distance de demi-tour", "m", 0.30, 0.20, 1.00, 0.05,
              "Le robot cherche une autre direction quand un obstacle est plus près que cela devant lui. "
              "Augmenter si la vitesse d'exploration augmente ; trop grand, il n'entre plus dans les petits espaces."),
    )),
    Group("Vitesses : trajet vers un point", "Vitesse maximale de chaque phase d'un trajet lancé par un clic sur la carte.", (
        Param("turn_speed", "Rotation au départ", "rad/s", "max_angular", 0.5, "max_angular", 0.1,
              "Phase 1 : le robot tourne sur place pour se mettre face au trajet."),
        Param("drive_speed", "Avance", "m/s", "max_linear", 0.10, "max_linear", 0.01,
              "Phase 2 : vitesse en ligne droite. Le robot ralentit de lui-même dans les virages, devant un obstacle "
              "et à l'arrivée."),
        Param("drive_turn", "Rotation en roulant", "rad/s", "max_angular", 0.5, "max_angular", 0.1,
              "Phase 2 : rotation maximale pour prendre un virage ou corriger le cap sans s'arrêter. "
              "Avec l'algorithme QP, baisser cette valeur fait aussi ralentir avant les virages serrés."),
        Param("hole_speed", "Près d'un trou", "m/s", 0.15, 0.05, 0.30, 0.01,
              "Vitesse à moins de 35 cm d'un trou inscrit sur la carte. Un trou n'est connu que là où un capteur "
              "de sol l'a vu : mieux vaut rester lent."),
        Param("touch_up_speed", "Derniers centimètres", "m/s", 0.04, 0.03, 0.10, 0.01,
              "Phase finale : à moins de 10 cm du but, le robot peut se décaler sans se retourner. "
              "Plus vite, il risque de dépasser le point."),
        Param("backoff_speed", "Recul", "m/s", 0.10, 0.05, 0.20, 0.01,
              "Vitesse du recul automatique devant un trou ou après un choc, en trajet et en exploration. Le recul après "
              "un choc dure 1,5 s : plus vite, le robot recule aussi plus loin."),
    )),
    Group("Accélérations", "Communes à tous les modes. Les arrêts de sécurité restent immédiats.", (
        Param("accel_linear", "Accélération", "m/s²", "accel_linear", 0.3, "accel_linear", 0.1,
              "Variation maximale de la vitesse, en accélérant comme en freinant. Baisser donne des mouvements plus doux, "
              "mais des arrêts plus longs au relâchement des touches."),
        Param("accel_angular", "Accélération de rotation", "rad/s²", "accel_angular", 2.0, "accel_angular", 0.5,
              "Variation maximale de la vitesse de rotation. Baisser si les roues patinent ou si la tête balance."),
        Param("brake_goal", "Freinage à l'arrivée", "m/s²", "brake_goal", 0.2, "brake_goal", 0.1,
              "Décélération prévue à l'approche du but. Plus bas, le robot commence à freiner plus tôt et s'arrête "
              "en douceur. Avec l'algorithme QP, sert aussi avant les virages."),
    )),
    Group("Choix du chemin (A*)", "Calcul du chemin sur la carte, avant la génération de trajectoire.", (
        Param("clearance", "Distance aux obstacles", "m", 0.165, 0.165, 0.30, 0.005,
              "Distance minimale entre le centre du robot, dont le rayon est de 12 cm, et un obstacle. Plus grand, le "
              "robot passe plus au large, mais refuse les passages étroits et les buts près des murs."),
        Param("unknown_cost", "Prudence dans l'inconnu", "×", 4.0, 1.0, 20.0, 0.5,
              "Un mètre en zone inconnue compte comme ce nombre de mètres en zone connue. À 1, le robot coupe à "
              "travers l'inconnu ; plus haut, il préfère un détour connu."),
        Param("replan_gain", "Gain exigé pour changer de trajet", "%", 3.0, 1.0, 30.0, 1.0,
              "Chaque seconde, le robot cherche un meilleur trajet ; il ne l'adopte que s'il gagne au moins cela. "
              "Trop bas, il hésite entre deux chemins équivalents ; trop haut, il ignore les raccourcis découverts."),
    )),
    Group("Génération de trajectoire", "Façon de transformer le chemin de A* en mouvement. "
          "Le choix s'applique aussitôt, même pendant un trajet.", (
        Choice("algorithm", "Algorithme", PURSUIT, (
            Option(PURSUIT, "Poursuite",
                   "Le robot vise un point situé un peu plus loin sur le chemin et ralentit quand son cap s'en écarte. "
                   "Simple et robuste ; c'est l'algorithme de la campagne d'essais."),
            Option(QP, "Programmation quadratique (QP)",
                   "Un solveur arrondit le chemin dans un couloir sans obstacle, puis calcule à l'avance la vitesse en chaque "
                   "point : le robot freine avant les virages au lieu d'y réagir. Si le calcul échoue, la poursuite prend le relais."),
        ), "Comparer les deux sur le même trajet : les durées s'affichent dans « Derniers trajets »."),
        Param("turn_first", "Écart pour tourner sur place", "°", 50.0, 20.0, 90.0, 5.0,
              "Si le robot est plus mal orienté que cela par rapport au trajet, il s'arrête et tourne sur place. "
              "Plus haut, il prend plus de virages en roulant, mais en s'écartant davantage du chemin."),
        Param("turn_done", "Écart pour repartir", "°", 12.0, 3.0, 18.0, 1.0,
              "La rotation sur place se termine quand l'écart de cap passe sous cette valeur ; le reste se corrige en "
              "roulant. Plus bas, départ mieux aligné mais plus tardif."),
    )),
    Group("Paramètres de la poursuite", "Utilisés par l'algorithme Poursuite, et si le calcul QP échoue.", (
        Param("lookahead", "Distance de visée", "m", 0.20, 0.08, 0.60, 0.01,
              "Distance du point visé sur le chemin. Courte : suivi fidèle, mais le robot peut osciller. "
              "Longue : mouvement plus souple, mais il coupe les virages."),
        Param("pursuit_gain", "Réactivité du cap", "1/s", 4.0, 1.0, 8.0, 0.5,
              "Vitesse de rotation demandée par radian d'écart de cap. Plus haut, le robot se réaligne plus vite ; "
              "trop haut, il oscille."),
    ), PURSUIT),
    Group("Paramètres du QP", "Utilisés par l'algorithme QP. Un changement recalcule aussitôt la trajectoire.", (
        Param("qp_corridor", "Demi-largeur du couloir", "m", 0.25, 0.05, 0.60, 0.05,
              "Écart maximal permis entre la trajectoire et le chemin de A*, de chaque côté. Le couloir est toujours "
              "rétréci près des obstacles. Large : virages plus ronds et plus rapides."),
        Param("qp_smooth", "Lissage du chemin", "m", 0.30, 0.05, 1.00, 0.05,
              "Longueur sur laquelle un angle est arrondi : règle le poids de la courbure dans le coût. Petit : "
              "la trajectoire colle au chemin de A* ; grand : courbes amples, limitées par le couloir."),
        Param("qp_speed_smooth", "Lissage de la vitesse", "m", 0.10, 0.0, 0.50, 0.05,
              "Longueur sur laquelle les changements d'accélération sont étalés : règle le poids des à-coups dans le "
              "coût. 0 : au plus vite ; grand : vitesse plus régulière, mais trajet plus long."),
        Param("qp_lateral", "Accélération dans les virages", "m/s²", 0.5, 0.1, 1.5, 0.1,
              "Accélération latérale maximale. Plus bas, le robot ralentit davantage dans les virages, ce qui convient "
              "au transport d'un objet. Au-delà de 0,6 environ, ce sont les moteurs qui limitent."),
        Param("qp_gain", "Correction du cap", "1/s", 4.0, 1.0, 8.0, 0.5,
              "Force avec laquelle le robot corrige son écart de cap par rapport à la trajectoire calculée. "
              "Trop haut, il oscille ; trop bas, il sort des virages mal orienté."),
        Param("qp_pull", "Rappel vers la trajectoire", "1/m", 4.0, 0.5, 10.0, 0.5,
              "Force avec laquelle le robot revient sur la trajectoire quand il s'en écarte de côté. "
              "Trop haut, il zigzague ; trop bas, il roule à côté."),
    ), QP),
    Group("Approche des obstacles", "Filtre de sécurité, actif dans tous les modes. Ces réglages ne peuvent que le rendre "
          "plus prudent.", (
        Param("stop_distance", "Marge d'arrêt", "m", "stop_distance", "stop_distance", 0.30, 0.01,
              "Distance à laquelle le robot s'arrête devant un obstacle, mesurée depuis sa coque. Au-delà de 0,10 m, "
              "il peut ne plus pouvoir franchir une porte ou finir un trajet près d'un mur."),
        Param("brake", "Freinage devant un obstacle", "m/s²", "brake", 0.1, "brake", 0.05,
              "Décélération prévue à l'approche d'un obstacle. Plus bas, le robot commence à ralentir de plus loin."),
    )),
)
ITEMS = {item.key: item for group in GROUPS for item in group.items}


class Settings:
    """Valeurs immuables, lues comme des attributs : `settings.drive_speed`."""

    def __init__(self, limits: Limits = Limits(), values: dict | None = None):
        self._limits = limits
        self._values = values or {k: self._default(item) for k, item in ITEMS.items()}

    def __getattr__(self, key: str):
        try:
            return self.__dict__["_values"][key]
        except KeyError:
            raise AttributeError(key) from None

    def _resolve(self, bound: float | str) -> float:
        return float(getattr(self._limits, bound) if isinstance(bound, str) else bound)

    def _range(self, p: Param) -> tuple[float, float]:
        high = self._resolve(p.high)
        return min(self._resolve(p.low), high), high

    def _default(self, item: Param | Choice) -> float | str:
        if isinstance(item, Choice):
            return item.default
        low, high = self._range(item)
        return max(low, min(high, self._resolve(item.default)))

    def changed(self, changes: dict) -> "Settings":
        """Copie modifiée ; ValueError si une seule valeur est invalide."""
        values = dict(self._values)
        for key, value in changes.items():
            item = ITEMS.get(key)
            if item is None:
                raise ValueError(f"réglage inconnu : {key!r}")
            if isinstance(item, Choice):
                if value not in [o.value for o in item.options]:
                    raise ValueError(f"{item.label} : choix inconnu {value!r}")
            else:
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    raise ValueError(f"{item.label} : nombre attendu")
                low, high = self._range(item)
                if not low - 1e-9 <= value <= high + 1e-9:
                    raise ValueError(f"{item.label} : valeur attendue entre {low:g} et {high:g} {item.unit}".rstrip())
                value = float(value)
            values[key] = value
        return Settings(self._limits, values)

    def describe(self) -> list[dict]:
        """Tout ce qu'il faut à la page web pour afficher les réglages."""
        def item(i: Param | Choice) -> dict:
            out = {"key": i.key, "label": i.label, "help": i.help, "value": self._values[i.key], "default": self._default(i)}
            if isinstance(i, Choice):
                return out | {"options": [vars(o) for o in i.options]}
            low, high = self._range(i)
            return out | {"unit": i.unit, "min": low, "max": high, "step": i.step}
        return [{"title": g.title, "help": g.help, "algorithm": g.algorithm, "items": [item(i) for i in g.items]}
                for g in GROUPS]
