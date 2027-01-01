"""Liaison UART avec la carte capteurs (voir docs/ICD_UART.md)."""
from __future__ import annotations

import binascii
import logging
import math
import struct
import threading
import time
from dataclasses import dataclass
from typing import Iterator

from .transport import open_transport

log = logging.getLogger(__name__)

SYNC = b"\xa5\x5a"
MSG_SENSORS, MSG_INFO, MSG_HEARTBEAT, MSG_GET_INFO = 0x01, 0x02, 0x81, 0x82
MAX_PAYLOAD = 128
N_RING, N_CLIFF = 24, 6  # faisceaux de couronne (3 par télémètre), capteurs de sol
STATUS_VALID, STATUS_FAULT = 0, 255
_SENSORS = struct.Struct("<IHBBih" + "HB" * (N_RING + N_CLIFF) + "HH")


def encode(msg_type: int, seq: int, payload: bytes = b"") -> bytes:
    body = bytes((msg_type, seq & 0xFF, len(payload))) + payload
    # crc_hqx = polynôme 0x1021 ; init 0xFFFF -> CRC-16/CCITT-FALSE
    return SYNC + body + struct.pack("<H", binascii.crc_hqx(body, 0xFFFF))


class FrameParser:
    def __init__(self) -> None:
        self._buf = bytearray()
        self.errors = 0

    def feed(self, data: bytes) -> Iterator[tuple[int, int, bytes]]:
        buf = self._buf
        buf += data
        while True:
            start = buf.find(SYNC)
            if start < 0:
                del buf[:-1]  # le dernier octet peut commencer une synchro
                return
            del buf[:start]
            if len(buf) < 5:
                return
            length = buf[4]
            if length <= MAX_PAYLOAD:
                if len(buf) < length + 7:
                    return
                crc, = struct.unpack_from("<H", buf, length + 5)
                if crc == binascii.crc_hqx(bytes(buf[2:length + 5]), 0xFFFF):
                    frame = buf[2], buf[3], bytes(buf[5:length + 5])
                    del buf[:length + 7]
                    yield frame
                    continue
            self.errors += 1
            del buf[:1]  # resynchronisation à l'octet suivant


@dataclass(frozen=True)
class SensorSnapshot:
    received: float  # time.monotonic()
    board_ms: int
    faults: int
    motor_en: bool
    heartbeat_ok: bool
    ready: bool
    cliffs: int
    ring: tuple[tuple[int, int], ...]  # (mm, statut)
    cliff: tuple[tuple[int, int], ...]
    vbat_motor: float  # V
    vbat_it: float
    gyro_ok: bool = False
    angle: float = 0.0  # rad, cumulé depuis le démarrage de la carte, zéro du gyromètre non corrigé
    turn_rate: float = 0.0  # rad/s

    @classmethod
    def decode(cls, payload: bytes, received: float) -> "SensorSnapshot":
        board_ms, faults, flags, cliffs, angle, rate, *v, vbat_motor, vbat_it = _SENSORS.unpack(payload)
        pairs = tuple(zip(v[::2], v[1::2]))
        return cls(received, board_ms, faults, bool(flags & 1), bool(flags & 2), bool(flags & 4),
                   cliffs, pairs[:N_RING], pairs[N_RING:], vbat_motor / 1000, vbat_it / 1000,
                   bool(flags & 8), math.radians(angle / 1000), math.radians(rate / 10))


class SensorLink:
    """Reçoit les mesures dans un thread ; le battement de cœur est émis par l'appelant."""

    def __init__(self, port: str, baud: int):
        self._port, self._baud = port, baud
        self._transport = None
        self._seq = 0
        self._running = True
        self.latest: SensorSnapshot | None = None
        self.firmware: str | None = None
        self.frames = self.lost = self.crc_errors = 0
        self._thread = threading.Thread(target=self._run, name="sensor-link", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        self._thread.join(2)

    def send(self, msg_type: int, payload: bytes = b"") -> None:
        transport = self._transport
        if transport is None:
            return
        self._seq += 1
        try:
            transport.write(encode(msg_type, self._seq, payload))
        except OSError as e:
            log.warning("carte capteurs : écriture impossible (%s)", e)

    def heartbeat(self, motors: bool) -> None:
        self.send(MSG_HEARTBEAT, bytes((motors,)))

    def _run(self) -> None:
        while self._running:
            try:
                transport = open_transport(self._port, self._baud)
            except OSError as e:
                log.warning("carte capteurs injoignable (%s)", e)
                time.sleep(1)
                continue
            log.info("carte capteurs connectée sur %s", self._port)
            self._transport = transport
            try:
                self.send(MSG_GET_INFO)
                self._receive(transport)
            except OSError as e:
                log.warning("carte capteurs perdue (%s)", e)
            finally:
                self._transport = None
                transport.close()

    def _receive(self, transport) -> None:
        parser = FrameParser()
        last_seq = None
        while self._running:
            for msg_type, seq, payload in parser.feed(transport.read(0.1)):
                if last_seq is not None:
                    self.lost += (seq - last_seq - 1) & 0xFF
                last_seq = seq
                if msg_type == MSG_SENSORS and len(payload) == _SENSORS.size:
                    self.frames += 1
                    self.latest = SensorSnapshot.decode(payload, time.monotonic())
                elif msg_type == MSG_INFO and len(payload) == 5:
                    self.firmware = "{}.{}.{}".format(*payload[:3])
            self.crc_errors = parser.errors
