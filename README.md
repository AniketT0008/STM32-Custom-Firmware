# Bare-Metal Firmware Labs

Register-level C firmware for the ATmega328P and STM32F446RE, with serial validation scripts for the STM32 project.

## Projects

| Project | Contents |
|---|---|
| [AVR labs](AVR/labs/) | LED output, delay-based blinking, button input and Timer1 polling on an Arduino Uno-compatible board. |
| [STM32 firmware](Firmware-Validation/main.c) | GPIO, TIM2 heartbeat, USART2 interrupt-driven RX/TX, command parsing, message queues and flow-control diagnostics. |
| [Validation log](Firmware-Validation/VALIDATION.md) | Hardware observations, test results and remaining uncertainties. |

The STM32 target is a NUCLEO-F446RE. The firmware assumes a 16 MHz clock for its timer and baud-rate settings. USART2 uses PA2 for TX and PA3 for RX at 115200 baud, 8N1. PA5 drives the user LED.

## Get the source

~~~sh
git clone --recurse-submodules https://github.com/AniketT0008/bare-metal-firmware-labs.git
cd bare-metal-firmware-labs
~~~

For an existing clone, run `git submodule update --init --recursive`. The pinned CMSIS core and STM32F4 device repositories supply the headers, startup assembly and system source.

## Build STM32 firmware

Install Python 3 and the Arm GNU embedded toolchain, including newlib. Make sure `arm-none-eabi-gcc`, `arm-none-eabi-objcopy` and `arm-none-eabi-size` are on PATH.

~~~sh
python scripts/build_stm32.py
~~~

The script builds `build/stm32/firmware.elf` and `build/stm32/firmware.bin` using the CMSIS startup files and the [linker script](STM32/Lab1-LED/linker.ld). Use `--output <directory>` to choose another output location.

To flash a NUCLEO-F446RE, connect its ST-LINK USB port with a data cable and copy the binary to the board's NOD_F446RE programming drive. Check the drive for FAIL.TXT if programming fails. Open the virtual COM port at 115200 baud, 8N1, to observe the firmware.

## Serial validation

~~~sh
python -m pip install -r requirements.txt
~~~

The scripts in [Firmware-Validation](Firmware-Validation/) use pySerial and currently default to COM5. Set the port to the one assigned to your board before running them. Only one program can normally open the port at a time.

- `validation.py` sends a 50-command STATUS burst and counts response markers. A marker alone does not establish that every line of the reply arrived.
- `validation2.py` measures the interval between XOFF and XON from the TEST FLOW command. Change `xonxoff` to compare driver settings.
- The [validation log](Firmware-Validation/VALIDATION.md) records observed results. Hardware tests require the board and are not run by CI.

Available commands include `PING`, `STATUS`, `ERRORS`, `RESET ERRORS`, `RESET COUNT`, `LED ON`, `LED OFF`, `LED AUTO`, `HEARTBEAT ON`, `HEARTBEAT OFF` and `TEST FLOW`. Send a newline or carriage return to finish a command. Command input is normalized to uppercase, with underscores and extra spaces handled.

Automatic XON/XOFF did not pause a PING in one recorded test. Separate timing tests confirmed that XOFF and XON reached Python several seconds apart. The cause in the host serial path remains under investigation.

## Build AVR labs

Install AVR-GCC and avr-libc. Each file in [AVR/labs](AVR/labs/) is a separate program. For example, from the repository root

~~~sh
avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -Os AVR/labs/led_on.c -o led_on.elf
avr-objcopy -O ihex -R .eeprom led_on.elf led_on.hex
~~~

Upload the HEX using your board's bootloader or programmer and the appropriate AVRDUDE settings. The Uno-compatible labs assume a 16 MHz clock and use PB5 for the D13 LED.

## Checks

GitHub Actions builds the STM32 firmware and each AVR lab on pushes and pull requests. These checks compile the source and do not verify physical board behavior. Generated binaries are excluded from version control.
