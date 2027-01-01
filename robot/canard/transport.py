"""Flux d'octets vers un port série local ou un pont série/TCP."""
from __future__ import annotations

import socket
from urllib.parse import urlsplit


class SerialTransport:
    def __init__(self, port: str, baud: int):
        import serial
        self._serial = serial.Serial(port, baud, timeout=0, write_timeout=0.1)

    def read(self, timeout: float) -> bytes:
        """Octets disponibles, après au plus `timeout` secondes ; b"" si rien."""
        self._serial.timeout = timeout
        first = self._serial.read(1)
        return first + self._serial.read(self._serial.in_waiting) if first else b""

    def write(self, data: bytes) -> None:
        self._serial.write(data)

    def flush_input(self) -> None:
        self._serial.reset_input_buffer()

    def close(self) -> None:
        self._serial.close()


class TcpTransport:
    def __init__(self, host: str, port: int):
        self._sock = socket.create_connection((host, port), timeout=1.0)
        self._sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def read(self, timeout: float) -> bytes:
        self._sock.settimeout(timeout)  # 0 = non bloquant
        try:
            data = self._sock.recv(4096)
        except (TimeoutError, BlockingIOError):
            return b""
        if not data:
            raise ConnectionError("liaison fermée")
        return data

    def write(self, data: bytes) -> None:
        self._sock.settimeout(0.1)
        self._sock.sendall(data)

    def flush_input(self) -> None:
        while self.read(0):
            pass

    def close(self) -> None:
        self._sock.close()


def open_transport(port: str, baud: int) -> SerialTransport | TcpTransport:
    if port.startswith("tcp://"):
        url = urlsplit(port)
        return TcpTransport(url.hostname, url.port)
    return SerialTransport(port, baud)
