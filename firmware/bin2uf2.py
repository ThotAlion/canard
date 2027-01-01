"""Convertit une image flash RP2040 (.bin) en .uf2."""
import struct
import sys

FLASH_BASE, FAMILY_RP2040, CHUNK = 0x10000000, 0xE48BFF56, 256


def convert(data: bytes) -> bytes:
    count = (len(data) + CHUNK - 1) // CHUNK
    out = bytearray()
    for i in range(count):
        chunk = data[i * CHUNK:(i + 1) * CHUNK].ljust(476, b"\0")
        out += struct.pack("<8I", 0x0A324655, 0x9E5D5157, 0x2000,
                           FLASH_BASE + i * CHUNK, CHUNK, i, count, FAMILY_RP2040)
        out += chunk + struct.pack("<I", 0x0AB16F30)
    return bytes(out)


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        image = convert(f.read())
    with open(sys.argv[2], "wb") as f:
        f.write(image)
