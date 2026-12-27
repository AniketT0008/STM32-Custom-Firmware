# STM32F446RE hardware validation

**Verdict: intermittent RX loss under sustained STATUS traffic.** The firmware can complete a 10,000-command burst, but the same setup has also dropped incoming bytes. The response queue reported no rejections in the repeat that failed at reply 5,967.

## Test setup

- NUCLEO-F446RE, ST-LINK virtual COM port, Windows, Python 3.11, pySerial 3.5, 115200 baud, 8N1.
- Firmware source [0858ffd](https://github.com/AniketT0008/STM32-Custom-Firmware/commit/0858ffd). The rebuilt binary matched the local file used for flashing. No device flash readback was performed.
- RX and TX rings each hold 255 usable bytes. The message queue holds 255 strings. A completed command waits for nine free message slots before dispatch.
- XOFF thresholds are 64 RX bytes or 128 messages. XON requires at most 16 RX bytes and 32 messages. The host receiver thread gates writes using a Python event.
- Each burst disables heartbeat output and resets error counters. The client sends all requests while a receiver thread collects lines, then validates replies in order. A failure stops validation, so the validated prefix alone cannot tell us how many replies were lost.

## Full STATUS bursts

Each trial sent 10,000 commands. The three error counters below are UART overruns, dropped RX bytes and rejected messages. The peak is the largest byte count in a completed XOFF interval.

| Trial | Complete replies validated | UART | RX | Messages | Peak | Result |
|---|---:|---:|---:|---:|---:|---|
| Original hardware run | 10,000 | 0 | 0 | 0 | 128 | Passed in 139.093 s |
| Independent repeat 1 | 5,966 | 0 | 290 | 0 | 625 | Failed at reply 5,967 |
| Independent repeat 2 | 10,000 | 0 | 0 | 0 | 168 | Passed in 138.563 s |

Reply 5,967 itself contained all nine lines and reported 70 RX drops and a peak of 34. The table uses the later ERRORS query, taken after the burst and before any counter reset. The firmware updates its maximum when it sends XON, so the current pause may be absent from a STATUS snapshot.

## What changed

| Configuration | First failure | Evidence |
|---|---|---|
| 128-byte RX ring, raised watermarks, immediate dispatch | 2,646 | Repeated STATUS headers. Post-run ERRORS showed 271 message rejections and zero RX drops. |
| 128-byte RX ring, command backpressure | 2,030 | Reply showed four RX drops, zero message rejections and a peak of 136 bytes. |
| 256-byte RX ring, command backpressure | Varies | See full bursts above. |

The message queue can drain while a command waits, but incoming bytes accumulate in the RX ring. At exactly 64 occupied slots the ring has 191 free bytes. The peak counts bytes read by the RX interrupt between loading XOFF and XON into the transmit data register. It does not measure simultaneous occupancy or isolate driver buffering from host scheduling. More than 191 bytes can arrive without loss if the parser drains enough during that interval.

## Edge cases and short burst

The independent edge run passed on COM5.

| Check | Observed result |
|---|---|
| Empty CR/LF sequences, CR alone, LF alone, split PING | Expected PONG replies in order |
| Whitespace-only command | Unknown command |
| PING padded to 63 bytes | PONG |
| 64, 65 and 128 bytes | One length error each, then a successful PING |
| Mixed case, underscores and repeated spaces | LED ON and OFF acknowledged, manual mode reported, AUTO restored |
| Heartbeat | Two consecutive counts, then periodic output disabled |
| TEST FLOW | XOFF to XON in 5.000 s, PONG afterward, all four diagnostics zero |
| 50 STATUS commands | 450 lines passed in 0.704 s, zero errors, peak 23 bytes |

The LED checks verify serial reports only. TEST FLOW measures control byte timing with a silent sender. The burst runs exercise the threaded sender. Neither test establishes a guaranteed upper bound on bytes in flight.

## Reproduce

Follow the [build and setup instructions](../README.md). Close other serial terminals and start in LED AUTO mode.

~~~sh
python Firmware-Validation/validate_edges.py --port COM5
python Firmware-Validation/validate_burst.py --port COM5 --count 50
python Firmware-Validation/validate_burst.py --port COM5 --count 10000
~~~

If a run fails, capture ERRORS before starting another test. Both scripts reset diagnostics. The burst check requires nine CRLF-terminated lines per reply, expected headers and mode, unsigned decimal counters, zero reported errors, a clean final ERRORS reply and a final PONG. Identical STATUS requests carry no sequence numbers.

See [earlier bench runs](HISTORY.md) for the original PING tests, driver investigation, flow control experiments and marker-only tests.
