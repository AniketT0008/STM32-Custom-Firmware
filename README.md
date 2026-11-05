# Bare-Metal AVR Labs

Milestone-based bare-metal C exercises using an Arduino Uno-compatible board with an ATmega328P. This repository records learning checkpoints; the exercises are not presented as a finished portfolio project.

## Progress

### Lab 1 — Turn on the built-in LED

- **Status:** Complete
- **Board/MCU:** Arduino Uno clone / ATmega328P (identified from the board)
- **Pin:** Arduino D13 maps to ATmega328P PB5
- **Source:** `.vscode/led_on/led_on.c` (current working-folder layout)
- **Implementation:** Configures PB5 as an output, drives it HIGH, then remains in an infinite loop.
- **Hardware result:** The author reported that the built-in LED illuminated after flashing.
- **Build workflow:** AVR-GCC creates an ELF; AVR-OBJCOPY converts it to Intel HEX; AVRDUDE uploads the HEX through the board's serial bootloader.

### Lab 2 — Blink the built-in LED

- **Status:** Source written; local ELF and HEX files were generated. Physical behavior has not been confirmed in this repository yet.
- **Source:** `.vscode/led_blink/led_blink.c`
- **Implementation:** Uses `_delay_ms()` to alternate PB5 LOW and HIGH with 1-second delays.
- **Clock assumption:** `F_CPU` is set to 16 MHz.

### Lab 3 — Read a button input

- **Status:** Source written; local ELF and HEX files were generated. Physical behavior has not been confirmed in this repository yet.
- **Source:** `.vscode/button_input/button_input.c`
- **Implementation:** Enables PB4's internal pull-up, reads the pin through PINB, and uses its level to control the PB5 LED.

Generated ELF and HEX files are excluded from version control. Rebuild them from the C source using the AVR toolchain.

## Next checkpoints

The next planned exercise is a hardware-timer-based LED blink. Later milestones may include interrupts, UART, and reusable peripheral drivers. Each is recorded only after the implementation and observed result are available.

## Hardware and toolchain notes

- AVR-GCC 7.3.0 was confirmed working on the author's Windows ARM64 laptop.
- The board was detected on COM6 during the initial upload.
- Pin and register details should be checked against the ATmega328P documentation when extending the firmware.
