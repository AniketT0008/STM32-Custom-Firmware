# Arduino Uno · ATmega328P labs

These standalone C programs explore the ATmega328P registers on a 16 MHz Uno-compatible board. Each lab builds independently.

| Lab | Focus |
|---|---|
| [LED output](labs/led_on.c) | Configure PB5 as a digital output |
| [Blink](labs/led_blink.c) | Toggle the LED with a software delay |
| [Button input](labs/button_input.c) | Read a digital input |
| [Hardware timer](labs/hardware_timer.c) | Poll Timer1 for timing |

## Build a lab

Install AVR-GCC and avr-libc. Each file in [labs](labs/) is a separate program. Run this example from the repository root.

~~~sh
avr-gcc -mmcu=atmega328p -DF_CPU=16000000UL -Os AVR/labs/led_on.c -o led_on.elf
avr-objcopy -O ihex -R .eeprom led_on.elf led_on.hex
~~~

Upload the HEX using your board's bootloader or programmer and the appropriate AVRDUDE settings. The Uno-compatible labs assume a 16 MHz clock and use PB5 for the D13 LED.

[Back to the STM32 project](../README.md)
