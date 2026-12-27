"""Build the STM32F446RE firmware with Arm GNU Toolchain. No hardware required."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "STM32/CMSIS/Core/CMSIS/Core/Include"
DEVICE = ROOT / "STM32/CMSIS/Device"
TEMPLATES = DEVICE / "Source/Templates"
LINKER = ROOT / "STM32/Lab1-LED/linker.ld"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/stm32")
    args = parser.parse_args()
    output = args.output.resolve()

    for path in (
        CORE / "core_cm4.h",
        DEVICE / "Include/stm32f446xx.h",
        TEMPLATES / "gcc/startup_stm32f446xx.s",
        TEMPLATES / "system_stm32f4xx.c",
        LINKER,
    ):
        if not path.is_file():
            sys.exit(f"Missing {path}. Run git submodule update --init --recursive.")

    for tool in ("arm-none-eabi-gcc", "arm-none-eabi-objcopy", "arm-none-eabi-size"):
        if shutil.which(tool) is None:
            sys.exit(f"Missing {tool}. Install Arm GNU Toolchain and add it to PATH.")

    output.mkdir(parents=True, exist_ok=True)
    flags = [
        "-mcpu=cortex-m4", "-mthumb", "-DSTM32F446xx",
        "-ffunction-sections", "-fdata-sections",
        f"-I{CORE}", f"-I{DEVICE / 'Include'}",
    ]
    sources = [
        (ROOT / "Firmware-Validation/main.c", "main.o"),
        (TEMPLATES / "gcc/startup_stm32f446xx.s", "startup.o"),
        (TEMPLATES / "system_stm32f4xx.c", "system.o"),
    ]
    try:
        for source, name in sources:
            subprocess.run(
                ["arm-none-eabi-gcc", *flags, "-Wall", "-Wextra",
                 "-c", str(source), "-o", str(output / name)],
                check=True,
            )
        elf = output / "firmware.elf"
        binary = output / "firmware.bin"
        subprocess.run(
            ["arm-none-eabi-gcc", *flags, "-T", str(LINKER),
             *(str(output / name) for _, name in sources),
             "--specs=nano.specs", "--specs=nosys.specs",
             "-Wl,--gc-sections", "-o", str(elf)],
            check=True,
        )
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", str(elf), str(binary)], check=True)
        subprocess.run(["arm-none-eabi-size", str(elf)], check=True)
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Build failed with exit code {exc.returncode}.")
    print(f"Built {binary}")


if __name__ == "__main__":
    main()
