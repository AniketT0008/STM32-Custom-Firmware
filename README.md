# Custom STM32F446RE UART firmware and hardware validation

A NUCLEO-F446RE runs a serial command interface written in register-level C. A Python client drives the board over the ST-LINK virtual COM port and checks each reply while the firmware continues servicing timer and UART interrupts.

**Hardware result** — 10,000 complete STATUS replies passed all 90,000 line checks in 139.422 seconds. The board reported zero UART overruns, RX buffer drops and message queue rejections in that run.

[Read the firmware](Firmware-Validation/main.c) · [Inspect the test](Firmware-Validation/validate_burst.py) · [See the bench results](Firmware-Validation/VALIDATION.md)

## How a command travels

~~~text
PC → PA3 → USART2 RX interrupt → RX ring → line parser → command handler
PC ← PA2 ← USART2 TX interrupt ← TX ring ← message queue ← response
~~~

TIM2 drives a 500 ms heartbeat. USART2 runs at 115200 baud, 8N1. Both configurations assume 16 MHz clocks. PA5 drives the user LED.

A short STATUS request produces nine lines of output. During bursts, requests can arrive faster than replies leave. The firmware gives XOFF and XON priority over queued output. A Python receiver thread reads these bytes and controls a shared event that gates the next write. Commands already in transit can still arrive.

On the tested Windows setup, PING reached the board during an automatic XOFF pause. With manual flow control, the same test took 4.453 seconds and the board counted zero bytes during the pause. The largest observed count during the full burst was 56 bytes.

**Open issue** — A sender that ignores XOFF can still overload the queues. Reserving room for an entire reply before executing a command remains future work.

## Get the source

~~~sh
git clone --recurse-submodules https://github.com/AniketT0008/stm32f446re-custom-firmware-and-validation.git
cd stm32f446re-custom-firmware-and-validation
~~~

For an existing clone, run `git submodule update --init --recursive`. The pinned CMSIS core and STM32F4 device repositories supply the headers, startup assembly and system source.

## Build STM32 firmware

Install Python 3 and the Arm GNU embedded toolchain, including newlib. Make sure `arm-none-eabi-gcc`, `arm-none-eabi-objcopy` and `arm-none-eabi-size` are on PATH.

~~~sh
python scripts/build_stm32.py
~~~

The script builds `build/stm32/firmware.elf` and `build/stm32/firmware.bin` using the CMSIS startup files and the [linker script](STM32/Lab1-LED/linker.ld). Use `--output <directory>` to choose another output location.

To flash a NUCLEO-F446RE, connect its ST-LINK USB port with a data cable and copy the binary to the board's NOD_F446RE programming drive. Check the drive for FAIL.TXT if programming fails. Open the virtual COM port at 115200 baud, 8N1, to observe the firmware.

## Run the hardware checks

Use Python 3.10 or newer. Close other serial terminals and substitute your board's port for COM5. Run these commands from the repository root with the firmware already flashed.

~~~sh
python -m pip install -r requirements.txt
python -m serial.tools.list_ports
python Firmware-Validation/validate_burst.py --port COM5 --count 50
python Firmware-Validation/validate_burst.py --port COM5 --count 10000
~~~

The validator disables heartbeat output, resets diagnostic counters and checks command normalization, invalid input, the 63-character boundary and recovery. It checks nine lines per STATUS reply, queries the error counters and ends with PING. It stops at the first failure. Send `HEARTBEAT ON` afterward to restore periodic output.

| Command | Effect |
|---|---|
| `PING` | Returns PONG |
| `STATUS` | Reports heartbeat, LED mode and diagnostics |
| `ERRORS`, `RESET ERRORS` | Read or clear diagnostic counters |
| `LED ON`, `LED OFF`, `LED AUTO` | Override PA5 or return it to timer control |
| `HEARTBEAT ON`, `HEARTBEAT OFF`, `RESET COUNT` | Control periodic output or reset the count |
| `TEST FLOW` | Request XOFF, then XON after ten timer interrupts |

End commands with CR or LF. The parser accepts mixed case, underscores and extra spaces.

## Checks

GitHub Actions builds the STM32 firmware and each AVR lab on pushes and pull requests. These checks compile the source and do not verify physical board behavior. Generated binaries are excluded from version control.

## Earlier work

[Arduino Uno register-level labs](AVR/) have their own source files and build instructions.
