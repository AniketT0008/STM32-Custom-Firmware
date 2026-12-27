# STM32 Custom Firmware

Bare-metal C firmware for the NUCLEO-F446RE. It configures GPIO, TIM2 and USART2 directly through registers. A serial command interface lets you control the onboard LED, monitor the heartbeat and inspect UART diagnostics while interrupts handle incoming and outgoing bytes.

A multithreaded Python client exercises the board over the ST-LINK virtual COM port. Two of three 10,000-command stress runs passed all 90,000 line checks each. The [bench report](Firmware-Validation/VALIDATION.md) records all three runs.

[Read the firmware](Firmware-Validation/main.c) · [Inspect the test](Firmware-Validation/validate_burst.py) · [See the bench results](Firmware-Validation/VALIDATION.md)

## How a command travels

~~~text
PC → PA3 → USART2 RX interrupt → RX ring → line parser → command handler
PC ← PA2 ← USART2 TX interrupt ← TX ring ← message queue ← response
~~~

TIM2 drives a 500 ms heartbeat. USART2 runs at 115200 baud, 8N1. Both configurations assume 16 MHz clocks. PA5 drives the user LED.

A short STATUS request produces nine lines of output. During bursts, requests can arrive faster than replies leave. The firmware gives XOFF and XON priority over queued output. A Python receiver thread reads these bytes and controls a shared event that gates the next write. Commands already in transit can still arrive.

### How the firmware handles bursts

The parser keeps one complete command in RAM until the message queue has at least nine free slots. That gives even the longest reply, STATUS, room to fit. While a command waits, the main loop keeps moving outgoing bytes to the TX ring and checking flow control. The RX interrupt can still accept incoming bytes.

| Queue | Usable capacity | Pause at | Resume at or below |
|---|---:|---:|---:|
| RX ring | 255 bytes | 64 | 16 |
| Message queue | 255 messages of up to 127 bytes each | 128 | 32 |
| TX ring | 255 bytes | — | — |

Either high watermark requests a pause. Both queues must reach their low thresholds to resume. The Python client handles XOFF and XON explicitly because automatic flow control failed to pause writes on the tested Windows connection. A peer that keeps sending can still exhaust the RX ring.

## Get the source

~~~sh
git clone --recurse-submodules https://github.com/AniketT0008/STM32-Custom-Firmware.git
cd STM32-Custom-Firmware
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
python Firmware-Validation/validate_edges.py --port COM5
python Firmware-Validation/validate_burst.py --port COM5 --count 50
python Firmware-Validation/validate_burst.py --port COM5 --count 10000
~~~

Start the edge checks in LED AUTO mode. They exercise command framing, input limits, LED mode reports, heartbeat output and the timed XOFF/XON interval. Both scripts reset error counters and leave heartbeat output off on success.

The burst validator checks command normalization, invalid input, the 63-character boundary and recovery. It checks nine lines per STATUS reply, queries the error counters and ends with PING. It stops at the first failure. Send `HEARTBEAT ON` afterward to restore periodic output.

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

## Future work

**Improve RX reliability during sustained bursts.** One of three 10,000-command runs dropped 290 incoming bytes. During the longest observed XOFF interval, the board received 625 bytes. All three runs recorded zero message queue rejections.

The next step is to measure how much data the host has already queued when it receives XOFF. Then test whether limiting outstanding writes prevents RX drops without reducing sustained throughput.

## Earlier work

[Arduino Uno register-level labs](AVR/) have their own source files and build instructions.
