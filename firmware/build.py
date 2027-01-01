"""Compile le firmware : python firmware/build.py  ->  firmware/build/canard_sensors.uf2

SDK : PICO_SDK_PATH, sinon clone local dans firmware/pico-sdk (téléchargé au besoin).
Micrologiciel des TMF8820 : fichier d'ams OSRAM, téléchargé car non redistribuable avec ce projet.
Compilateur : PICO_TOOLCHAIN_PATH, sinon arm-none-eabi-gcc du PATH.
"""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
SDK_VERSION = "2.2.0"
TMF_IMAGE_URL = ("https://raw.githubusercontent.com/sparkfun/SparkFun_Qwiic_TMF882X_Arduino_Library/"
                 "f4be0ec4cd44863bf80008f6631ebeec7f18d617/src/tof_bin_image.c")
TMF_IMAGE_SHA256 = "b6c706c24b5af57d0c80d2d4586c2d8d7b6465f651446de1c2998690e7b04816"


def find_sdk() -> pathlib.Path:
    if os.environ.get("PICO_SDK_PATH"):
        return pathlib.Path(os.environ["PICO_SDK_PATH"])
    sdk = HERE / "pico-sdk"
    if not (sdk / "pico_sdk_init.cmake").exists():
        subprocess.run(["git", "clone", "--depth", "1", "--branch", SDK_VERSION,
                        "https://github.com/raspberrypi/pico-sdk.git", str(sdk)], check=True)
    return sdk


def tmf_image(build: pathlib.Path) -> None:
    """Écrit tmf8820_image.h, le micrologiciel que chaque TMF8820 reçoit à la mise sous tension."""
    header = build / "tmf8820_image.h"
    if header.exists():
        return
    with urllib.request.urlopen(TMF_IMAGE_URL, timeout=60) as r:
        text = r.read().decode("latin-1")
    body = text[text.index("{") + 1:text.index("}")]
    data = bytes(int(v, 16) for v in re.findall(r"0x([0-9A-Fa-f]{2})", body))
    if hashlib.sha256(data).hexdigest() != TMF_IMAGE_SHA256:
        sys.exit("micrologiciel TMF8820 inattendu : " + TMF_IMAGE_URL)
    build.mkdir(exist_ok=True)
    header.write_text("#include <stdint.h>\nstatic const uint8_t tmf8820_image[] = {" + ",".join(map(str, data)) + "};\n")


def main() -> None:
    toolchain = os.environ.get("PICO_TOOLCHAIN_PATH")
    ninja = shutil.which("ninja") or shutil.which("ninja", path=str(pathlib.Path(sys.executable).parent))
    if not ninja or not shutil.which("cmake"):
        sys.exit("Il faut cmake et ninja (pip install ninja).")
    if not toolchain and not shutil.which("arm-none-eabi-gcc"):
        sys.exit("Il faut arm-none-eabi-gcc dans le PATH, ou PICO_TOOLCHAIN_PATH.")
    sdk = find_sdk()
    build = HERE / "build"
    tmf_image(build)
    args = ["cmake", "-S", str(HERE), "-B", str(build), "-G", "Ninja",
            f"-DCMAKE_MAKE_PROGRAM={pathlib.Path(ninja).as_posix()}",
            f"-DPICO_SDK_PATH={sdk.as_posix()}",
            f"-DPython3_EXECUTABLE={pathlib.Path(sys.executable).as_posix()}",
            "-DCMAKE_BUILD_TYPE=Release"]
    if toolchain:
        args.append(f"-DPICO_TOOLCHAIN_PATH={pathlib.Path(toolchain).as_posix()}")
    subprocess.run(args, check=True)
    subprocess.run(["cmake", "--build", str(build)], check=True)
    print(build / "canard_sensors.uf2")


if __name__ == "__main__":
    main()
