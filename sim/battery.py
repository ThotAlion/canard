"""Batteries LiPo et bilan de puissance.

Les consommations viennent des documentations quand elles existent ; les autres
sont des hypothèses signalées comme telles, à remplacer par des mesures.
"""
from __future__ import annotations

# Tension à vide d'un élément LiPo selon la charge restante
OCV = ((0.0, 3.00), (0.05, 3.45), (0.10, 3.60), (0.25, 3.70), (0.45, 3.80), (0.62, 3.90), (0.78, 4.00), (1.0, 4.20))
CONVERTER_EFFICIENCY = 0.90  # hypothèse : régulateur à découpage 5 V
USABLE = 0.80  # décharge maximale prévue en service

PI_POWER = 4.5  # W, hypothèse : un cœur chargé (2,6 W au repos, 6,2 W au maximum)
CAMERA_POWER = 1.0  # W par caméra USB, hypothèse
RING_POWER = 0.141  # W par TMF8820 à 30 Hz (fiche DS000693)
CLIFF_POWER = 0.066  # W par VL53L4CD, 20 mA sous 3,3 V, hypothèse
BOARD_POWER = 0.1  # W, RP2040 et centrale inertielle, hypothèse


def it_load(cameras: int = 2, ring: int = 8, cliff: int = 6, pi: float = PI_POWER) -> float:
    return pi + cameras * CAMERA_POWER + ring * RING_POWER + cliff * CLIFF_POWER + BOARD_POWER


class Battery:
    def __init__(self, cells: int, capacity_ah: float, resistance: float):
        self.cells, self.capacity, self.resistance = cells, capacity_ah, resistance
        self.charge = 1.0
        self.power = 0.0  # W, côté batterie
        self.energy = 0.0  # Wh fournis

    @property
    def open_voltage(self) -> float:
        for (c0, v0), (c1, v1) in zip(OCV, OCV[1:]):
            if self.charge <= c1:
                return self.cells * (v0 + (v1 - v0) * (self.charge - c0) / (c1 - c0))
        return self.cells * OCV[-1][1]

    @property
    def voltage(self) -> float:
        return self.open_voltage - self.resistance * self.power / self.open_voltage

    def draw(self, load: float, dt: float) -> None:
        """Alimente `load` watts à travers le régulateur pendant `dt` secondes."""
        self.power = load / CONVERTER_EFFICIENCY if self.charge > 0 else 0.0
        self.energy += self.power * dt / 3600
        self.charge = max(0.0, self.charge - self.power / self.open_voltage * dt / 3600 / self.capacity)

    def endurance(self, load: float) -> float:
        """Heures d'autonomie pour une charge constante, limitées à USABLE."""
        test = Battery(self.cells, self.capacity, self.resistance)
        seconds = 0
        while test.charge > 1 - USABLE and seconds < 48 * 3600:
            test.draw(load, 60)
            seconds += 60
        return seconds / 3600


def motor_pack() -> Battery:
    return Battery(2, 5.0, 0.04)


def it_pack() -> Battery:
    return Battery(3, 8.0, 0.04)
