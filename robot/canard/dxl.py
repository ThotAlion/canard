"""Bus Dynamixel (protocole 2.0) et table de contrôle du XL-330."""
from __future__ import annotations

import math
import struct
import time
from dataclasses import dataclass

from .transport import open_transport

HEADER = b"\xff\xff\xfd"
BROADCAST = 0xFE
PING, READ, WRITE, SYNC_WRITE, STATUS = 0x01, 0x02, 0x03, 0x83, 0x55

# Table de contrôle du XL-330
ADDR_RETURN_DELAY, ADDR_OPERATING_MODE = 9, 11
ADDR_TORQUE_ENABLE, ADDR_HARDWARE_ERROR = 64, 70
ADDR_BUS_WATCHDOG, ADDR_GOAL_VELOCITY = 98, 104
ADDR_PRESENT_CURRENT, ADDR_PRESENT_VELOCITY, ADDR_PRESENT_POSITION = 126, 128, 132
ADDR_PRESENT_VOLTAGE, ADDR_PRESENT_TEMPERATURE = 144, 146
VELOCITY_MODE = 1
VELOCITY_UNIT = 0.229 * 2 * math.pi / 60  # rad/s par unité
PULSES_PER_TURN = 4096
WATCHDOG_UNIT = 0.020  # s
WATCHDOG_TRIPPED = 0xFF

# Sans trame pendant ce délai, le moteur s'arrête de lui-même.
BUS_WATCHDOG = 5  # x 20 ms


def _crc_table() -> tuple[int, ...]:
    table = []
    for i in range(256):
        crc = i << 8
        for _ in range(8):
            crc = (crc << 1 ^ 0x8005 if crc & 0x8000 else crc << 1) & 0xFFFF
        table.append(crc)
    return tuple(table)


_CRC = _crc_table()


def crc16(data: bytes) -> int:
    crc = 0
    for b in data:
        crc = (crc << 8 & 0xFFFF) ^ _CRC[(crc >> 8) ^ b]
    return crc


def encode(dxl_id: int, instruction: int, params: bytes = b"") -> bytes:
    body = (bytes((instruction,)) + params).replace(HEADER, HEADER + b"\xfd")
    head = HEADER + b"\x00" + struct.pack("<BH", dxl_id, len(body) + 2) + body
    return head + struct.pack("<H", crc16(head))


class PacketParser:
    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, data: bytes) -> list[tuple[int, int, bytes]]:
        """Renvoie les paquets complets : (id, instruction, paramètres)."""
        buf, out = self._buf, []
        buf += data
        while True:
            start = buf.find(HEADER)
            if start < 0:
                del buf[:-2]
                return out
            del buf[:start]
            if len(buf) < 7:
                return out
            dxl_id, length = struct.unpack_from("<BH", buf, 4)
            if buf[3] == 0 and 3 <= length <= 256:
                if len(buf) < 7 + length:
                    return out
                packet = bytes(buf[:7 + length])
                if crc16(packet[:-2]) == struct.unpack("<H", packet[-2:])[0]:
                    body = packet[7:-2].replace(HEADER + b"\xfd", HEADER)
                    out.append((dxl_id, body[0], body[1:]))
                    del buf[:7 + length]
                    continue
            del buf[:1]


@dataclass(frozen=True)
class ServoState:
    position: int  # impulsions, cumulées sur plusieurs tours (32 bits signés)
    velocity: float  # rad/s
    current: float  # A
    voltage: float
    temperature: int
    alert: bool
    watchdog_tripped: bool


class ServoBus:
    def __init__(self, port: str, baud: int):
        self._transport = open_transport(port, baud)
        self._parser = PacketParser()

    def close(self) -> None:
        self._transport.close()

    def _request(self, dxl_id: int, instruction: int, params: bytes = b"",
                 timeout: float = 0.008) -> tuple[int, bytes] | None:
        """Envoie une instruction ; renvoie (erreur, données) ou None sans réponse."""
        self._transport.flush_input()
        self._parser = PacketParser()
        self._transport.write(encode(dxl_id, instruction, params))
        deadline = time.monotonic() + timeout
        while (left := deadline - time.monotonic()) > 0:
            for pid, inst, data in self._parser.feed(self._transport.read(left)):
                # Filtre aussi l'écho de notre propre émission (bus semi-duplex).
                if inst == STATUS and pid == dxl_id and data:
                    return data[0], data[1:]
        return None

    def read(self, dxl_id: int, addr: int, size: int) -> tuple[int, bytes] | None:
        reply = self._request(dxl_id, READ, struct.pack("<HH", addr, size))
        return reply if reply and len(reply[1]) == size else None

    def write(self, dxl_id: int, addr: int, data: bytes) -> bool:
        reply = self._request(dxl_id, WRITE, struct.pack("<H", addr) + data)
        return reply is not None and reply[0] & 0x7F == 0

    def setup_wheel(self, dxl_id: int) -> bool:
        """Mode vitesse, réponse immédiate, chien de garde de bus, couple actif."""
        # Écrire 0 efface un éventuel déclenchement, qui bloquerait les consignes.
        if not self.write(dxl_id, ADDR_BUS_WATCHDOG, b"\0"):
            return False
        for addr, value in ((ADDR_RETURN_DELAY, 0), (ADDR_OPERATING_MODE, VELOCITY_MODE)):
            # EEPROM : n'écrire que si nécessaire, pour ne pas l'user.
            current = self.read(dxl_id, addr, 1)
            if current is None:
                return False
            if current[1][0] != value:
                if not self.write(dxl_id, ADDR_TORQUE_ENABLE, b"\0") or \
                        not self.write(dxl_id, addr, bytes((value,))):
                    return False
        return (self.write(dxl_id, ADDR_GOAL_VELOCITY, bytes(4))
                and self.write(dxl_id, ADDR_TORQUE_ENABLE, b"\1")
                and self.write(dxl_id, ADDR_BUS_WATCHDOG, bytes((BUS_WATCHDOG,))))

    def read_state(self, dxl_id: int) -> ServoState | None:
        reply = self.read(dxl_id, ADDR_BUS_WATCHDOG, ADDR_PRESENT_TEMPERATURE + 1 - ADDR_BUS_WATCHDOG)
        if reply is None:
            return None
        error, d = reply
        current, velocity, position = struct.unpack_from("<hii", d, ADDR_PRESENT_CURRENT - ADDR_BUS_WATCHDOG)
        voltage, temperature = struct.unpack_from("<HB", d, ADDR_PRESENT_VOLTAGE - ADDR_BUS_WATCHDOG)
        return ServoState(position, velocity * VELOCITY_UNIT, current / 1000, voltage / 10,
                          temperature, bool(error & 0x80), d[0] == WATCHDOG_TRIPPED)

    def write_velocity(self, speeds: dict[int, float]) -> None:
        """Consigne de vitesse de chaque roue (rad/s), en un seul paquet."""
        params = struct.pack("<HH", ADDR_GOAL_VELOCITY, 4)
        for dxl_id, speed in speeds.items():
            params += struct.pack("<Bi", dxl_id, round(speed / VELOCITY_UNIT))
        self._transport.write(encode(BROADCAST, SYNC_WRITE, params))
