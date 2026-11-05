# Bare-Metal AVR Labs

Milestone-based bare-metal C exercises using an Arduino Uno-compatible board with an ATmega328P. This repository records learning checkpoints; the first LED exercise is not presented as a finished portfolio project.

## Progress

### Lab 1 — Turn on the built-in LED

- **Status:** Complete
- **Board/MCU:** Arduino Uno clone / ATmega328P (identified from the board)
- **Pin:** Arduino D13 maps to ATmega328P PB5
- **Source:** `.vscode/led_on/led_on.c` (current working-folder layout)
- **Implementation:** Configures PB5 as an output, drives it HIGH, then remains in an infinite loop.
- **Hardware result:** The author reported that the built-in LED illuminated after flashing.
- **Build workflow:** AVR-GCC creates an ELF; AVR-OBJCOPY converts it to Intel HEX; AVRDUDE uploads the HEX through the board's serial bootloader.

Generated ELF and HEX files are excluded from version control. Rebuild them from the C source using the AVR toolchain.

## Next checkpoint

Blink the LED with a software delay. Later milestones include GPIO input, timers, interrupts, UART, and reusable peripheral drivers. Each is recorded only after the implementation and observed result are available.

## Hardware and toolchain notes

- AVR-GCC 7.3.0 was confirmed working on the author's Windows ARM64 laptop.
- The board was detected on COM6 during the initial upload.
- Pin and register details should be checked against the ATmega328P documentation when extending the firmware.
