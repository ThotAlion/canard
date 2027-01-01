"""Trois XL330-M288 virtuels sur un bus Dynamixel 2.0 exposé en TCP."""
from __future__ import annotations

import math
import socket
import struct
import threading
import time

from canard import dxl

# Documentation ROBOTIS, sous 5 V
STALL_TORQUE = 0.52  # N·m
STALL_CURRENT = 1.47  # A
NO_LOAD_SPEED = 103 * 2 * math.pi / 60  # rad/s
STANDBY_CURRENT = 0.017  # A
SUPPLY = 5.0
RESISTANCE = SUPPLY / STALL_CURRENT
MAX_PWM = 885
BOOT_TIME = 0.25
EEPROM_END = 64
# Table de contrôle : (adresse, taille) accessibles en écriture
WRITABLE = {7: 1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1, 13: 1, 20: 4, 24: 4, 31: 1, 32: 2, 34: 2, 36: 2, 38: 2,
            44: 4, 48: 4, 52: 4, 60: 1, 62: 1, 63: 1, 64: 1, 65: 1, 68: 1, 76: 2, 78: 2, 80: 2, 82: 2, 84: 2,
            88: 2, 90: 2, 98: 1, 100: 2, 102: 2, 104: 4, 108: 4, 112: 4, 116: 4}
ERR_INSTRUCTION, ERR_RANGE, ERR_ACCESS = 0x02, 0x04, 0x07


class VirtualXL330:
    def __init__(self, dxl_id: int, offset: float):
        self.id = dxl_id
        self._offset = offset  # calage mécanique du codeur
        self.table = bytearray(148)
        self._put("<H", 0, 1200)
        self.table[6], self.table[7], self.table[8], self.table[9] = 50, dxl_id, 3, 250
        self.table[11], self.table[31], self.table[63] = 3, 70, 53
        self._put("<HH", 32, 70, 35)
        self._put("<HH", 36, MAX_PWM, 1750)
        self._put("<i", 44, 445)
        self._powered_at: float | None = None
        self._last_packet = 0.0
        self._turns = 0.0
        self.temperature = 31  # °C, modifiable pour les essais
        self.hardware_error = 0
        self.scale = 1.0  # roue usée : le codeur annonce plus (ou moins) que le déplacement réel
        self.duty = self.current = self.power = 0.0
        self._reset_ram()

    def _put(self, fmt: str, addr: int, *values) -> None:
        struct.pack_into(fmt, self.table, addr, *values)

    def _get(self, fmt: str, addr: int):
        return struct.unpack_from(fmt, self.table, addr)[0]

    def _reset_ram(self) -> None:
        self.table[EEPROM_END:] = bytes(len(self.table) - EEPROM_END)
        self.table[68] = 2
        self._put("<HH", 76, 1600, 180)
        self._integral = 0.0
        self._first = True

    def set_power(self, on: bool, t: float) -> None:
        if on and self._powered_at is None:
            self._reset_ram()
            self._powered_at = t
        elif not on:
            self._powered_at = None

    def online(self, t: float) -> bool:
        return self._powered_at is not None and t - self._powered_at >= BOOT_TIME

    @property
    def goal(self) -> float:
        return self._get("<i", 104) * dxl.VELOCITY_UNIT

    def step(self, t: float, dt: float, angle: float, speed: float) -> float:
        """Un pas de la boucle de vitesse. Renvoie le rapport cyclique (-1 à 1)."""
        if self._powered_at is None:
            self.duty = self.current = self.power = 0.0
            return 0.0
        if self.hardware_error:
            self.table[70], self.table[64] = self.hardware_error, 0
        torque_on = self.online(t) and self.table[64] and self.table[11] == dxl.VELOCITY_MODE
        watchdog = self.table[98]
        if torque_on and 0 < watchdog < 128 and t - self._last_packet > watchdog * dxl.WATCHDOG_UNIT:
            self.table[98] = dxl.WATCHDOG_TRIPPED
            self._put("<i", 104, 0)
        if torque_on:
            limit = self._get("<i", 44)
            error = max(-limit, min(limit, self._get("<i", 104))) - speed / dxl.VELOCITY_UNIT
            # Période interne non documentée : intégrale supposée à 1 kHz.
            self._integral += self._get("<H", 76) / 65536 * error * dt * 1000
            self._integral = max(-MAX_PWM, min(MAX_PWM, self._integral))
            pwm = self._get("<H", 78) / 128 * error + self._integral
            self.duty = max(-1.0, min(1.0, pwm / MAX_PWM))
            self.current = (self.duty - speed / NO_LOAD_SPEED) * STALL_CURRENT
        else:
            self.duty = self.current = self._integral = 0.0
        # Le régulateur ne récupère pas l'énergie de freinage.
        self.power = SUPPLY * (STANDBY_CURRENT + max(0.0, self.duty * self.current))
        pulses = (angle * self.scale + self._offset) / (2 * math.pi) * dxl.PULSES_PER_TURN
        if self._first:  # à la mise sous tension, la position repart dans le premier tour
            self._turns = math.floor(pulses / dxl.PULSES_PER_TURN) * dxl.PULSES_PER_TURN
            self._first = False
        self._put("<hhii", 124, round(self.duty * MAX_PWM), round(self.current * 1000),
                  round(speed / dxl.VELOCITY_UNIT), math.floor(pulses - self._turns))
        self._put("<HB", 144, round(SUPPLY * 10), self.temperature)
        return self.duty

    @property
    def torque_on(self) -> bool:
        return self._powered_at is not None and bool(self.table[64])

    def touch(self, t: float) -> None:
        self._last_packet = t

    def write(self, addr: int, data: bytes) -> int:
        end = addr + len(data)
        while addr < end:
            size = WRITABLE.get(addr)
            if size is None or addr + size > end or (addr < EEPROM_END and self.table[64]):
                return ERR_ACCESS
            if self.table[98] == dxl.WATCHDOG_TRIPPED and addr in (100, 102, 104, 116):
                return ERR_RANGE
            self.table[addr:addr + size], data = data[:size], data[size:]
            addr += size
        return 0


class ServoBusServer:
    def __init__(self, port: int, servos: list[VirtualXL330], clock):
        self.servos, self._clock = servos, clock
        self.cut = False  # câble débranché
        self.lock = threading.Lock()
        self._server = socket.create_server(("127.0.0.1", port))
        threading.Thread(target=self._serve, name="servo-bus", daemon=True).start()

    def _serve(self) -> None:
        while True:
            sock, _ = self._server.accept()
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            parser = dxl.PacketParser()
            try:
                while data := sock.recv(4096):
                    if self.cut:
                        continue
                    for packet in parser.feed(data):
                        with self.lock:
                            reply = self._handle(*packet)
                        if reply:
                            time.sleep(0.0003)  # délai de réponse et transmission
                            sock.sendall(reply)
            except OSError:
                pass
            finally:
                sock.close()

    def _handle(self, target: int, instruction: int, params: bytes) -> bytes:
        t = self._clock()
        online = [s for s in self.servos if s.online(t)]
        for s in online:
            s.touch(t)
        if instruction == dxl.SYNC_WRITE:
            addr, size = struct.unpack_from("<HH", params)
            for i in range(4, len(params), size + 1):
                for s in online:
                    if s.id == params[i]:
                        s.write(addr, params[i + 1:i + 1 + size])
            return b""
        out = b""
        for s in online:
            if target not in (s.id, dxl.BROADCAST):
                continue
            data = b""
            if instruction == dxl.PING:
                error, data = 0, bytes(s.table[0:2]) + bytes(s.table[6:7])
            elif instruction == dxl.READ:
                addr, size = struct.unpack_from("<HH", params)
                error = 0 if addr + size <= len(s.table) else ERR_RANGE
                data = b"" if error else bytes(s.table[addr:addr + size])
            elif instruction == dxl.WRITE:
                error = s.write(struct.unpack_from("<H", params)[0], params[2:])
            else:
                error = ERR_INSTRUCTION
            if s.table[70]:
                error |= 0x80
            if target != dxl.BROADCAST or instruction == dxl.PING:
                out += dxl.encode(s.id, dxl.STATUS, bytes((error,)) + data)
        return out
