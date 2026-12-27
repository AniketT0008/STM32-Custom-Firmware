# STM32F446RE firmware validation log

**Run 001** — 998 of 1,000 first reads matched PONG exactly (99.8%). Two reads differed (0.2%). The test did not record those bytes, so delivery reliability is still unknown.

## Build and hardware milestones

| Stage | Work and evidence |
|---|---|
| Bare-metal setup | Built with Arm GNU GCC for Cortex-M4 Thumb, CMSIS device/core headers, startup and system objects, and a linker script. Used register-level C. Early linker warnings involved unused OS syscall stubs. |
| GPIO and timers | Enabled GPIOA through RCC AHB1 and TIM2 through APB1. PA5 drives LD2. With a 16 MHz timer clock, PSC 15999 and ARR 499 give one update every 500 ms. Configured UG, UIF, UIE, NVIC and CEN. Observed LED blinking. Interrupt sets a flag and main counts serviced heartbeats. Multiple ticks can merge if main stalls. |
| First flash | Pico H CMSIS-DAP over SWD identified a Cortex-M4 with 512 KiB flash. Early writes stalled or fell back to single accesses. The earlier TX build subsequently verified 1,972 bytes in OpenOCD. RAM counter advanced from 26 to 29. |
| UART transmission | Configured USART2 on PA2 AF7 with BRR 139 at 16 MHz PCLK1, 115200 baud, 8N1. Implemented TXE polling, character and string output, decimal conversion and numbered heartbeat messages. |
| Reception | Configured PA3 AF7, RE, RXNEIE and the USART2 IRQ. Moved from polling to an interrupt-driven single-byte echo, then a 64-slot circular buffer with 63 usable slots. The ISR reads SR then DR, counts ORE events and drops a new byte if the software queue is full. Main consumes bytes in order. |
| Command processing | Implemented null termination, CR/LF handling, ignoring empty lines, and discarding oversized commands through the next delimiter. Input limit is 63 bytes before normalization. ASCII lowercase becomes uppercase, underscores become spaces, repeated and outer spaces are removed. Whitespace-only input currently produces Unknown command. |
| Controls and diagnostics | Manual LED control leaves timer events running. Disabling heartbeat output leaves counting enabled. STATUS includes mode, heartbeat and errors. RESET ERRORS masks USART2 IRQ during counter reset. Hardware overruns and software queue drops are separate counters. |
| USB troubleshooting | Initially no serial port on the onboard connection. Restored CN2 jumpers for onboard debugging and replaced Mini-B cable. Windows detected ST-LINK/V2-1 on COM5, VID 0483, PID 374B. Python 3.11 with pySerial 3.5 opened and closed the port successfully. |
| Earlier firmware serial check | Received consecutive heartbeat values 2880–2884 and, in another capture, 6–10. This confirmed the board-to-laptop path. |
| Command firmware flash | Rebuilt and linked both IRQ handlers. GNU size reported text 3936, data 8, BSS 1656 bytes. OpenOCD could not open onboard debug interface (Windows code 28). Copied latest.bin to NOD_F446RE programming drive. No FAIL.TXT appeared. Confirmed execution by serial responses. No independent flash readback for this build. |

## Command coverage on the physical board

| Command | Evidence |
|---|---|
| PING | Received PONG in a direct test. Repeated test below. |
| STATUS | Sent mixed-case input with two spaces on each side. Report received below. |
| LED ON, LED OFF, LED AUTO | Implemented. Verify physical state and persistence across timer ticks. |
| HEARTBEAT ON, HEARTBEAT OFF | Implemented. Check silence, continued counting and resumption. |
| ERRORS, RESET ERRORS | Implemented. STATUS displayed zero counts before the repeated run. Standalone queries and reset under load still pending. |
| RESET COUNT | Implemented. Check reset allowing for subsequent timer ticks. |

Captured serial output, including surrounding heartbeat lines, for PING followed by "  sTaTuS  ":

~~~text
Heartbeat: 26
PONG
STATUS
SYSTEM STATUS
Heart Beat: ON
Heartbeat: 26
LED MODE: AUTO
UART Overruns: 0
Buffer Overflows: 0
Heartbeat: 27
~~~

Separate software simulation covered mixed case, repeated underscores, multiple spaces and blank normalized input. Only the examples observed on the board above count as hardware evidence. Earlier compiler checks flagged signed/unsigned length comparisons and a shadowed command_overflow variable.

## Run 001 — 1,000 sequential PING writes

User-run Python test, COM5, 115200 8N1, one-second read timeout. Each iteration sends one command and compares exactly one line. Heartbeat output was not explicitly disabled. The final False is the expected closed-port state.

### Original test snapshot

~~~python
import serial.tools.list_ports
x = serial.tools.list_ports.comports()
for i in x:
    print(i.device, i.description, i.vid, i.pid)

stm = serial.Serial("COM5", 115200, timeout=1)

x = 0
print(stm.is_open)
for i in range(1000):
    stm.write(b"PING\r\n")
    if(stm.readline() != b'PONG\r\n'):
        x+= 1

print(x)

stm.close()
print(stm.is_open)
~~~

### Recorded terminal output

~~~text
COM5 USB Serial Device (COM5) 1155 14155
True
2
False
~~~

The script counted mismatches without retaining their contents. A heartbeat, timeout, partial read or unexpected reply could each cause a mismatch. A queued PONG can be read on a later iteration. No timing or post-run counter readings were captured. The two mismatches cannot establish two lost packets or identify a cause.

## Next validation steps

1. Repeat with heartbeat enabled, logging iteration, elapsed time and exact bytes for unexpected lines. Wait for PONG under a fixed deadline. Record background lines separately.
2. Repeat with heartbeat disabled after confirming its acknowledgement. Compare error counters before and after each run. Restore the original heartbeat setting.
3. Test all remaining commands, 63/64-byte inputs, blank lines, recovery after oversized input, queue wraparound, and burst traffic.
4. Integrate Arduino fault injection, automate pass/fail checks, and document reproducible results. Optional extension — compare interrupt and DMA reception.

For each new run append the build identifier, configuration, inputs, raw observations, expected outcome, verdict and unresolved questions.

## Snapshot identifiers

SHA-256 values for files present when this report was prepared. The binary is the workspace build artifact. The source hash identifies the current saved file.

- latest.bin — 6AC0EA3C5EB25BF5FF3272972F1E9D98CEDA8EB2BEC11D83D96CDE4257EB3B46
- main.c — 49CEEC8FB579AC3807E2A283C0D89EB4A15DD935D255F086A6E110D69CCFAC78

## Run 002 — 10,000 PING writes with heartbeat enabled

User-run test on COM5. One readline per write, logging every nonmatching line. 9,986 exact PONG reads (99.86%), 12 heartbeat lines and 2 Unknown command replies. No empty reads reported. Iteration numbers, remaining queued replies and error counter deltas were not captured.

~~~python
x = 0
print(stm.is_open)
for i in range(10000):
    stm.write(b"PING\r\n")
    g = stm.readline()
    if g != b"PONG\r\n":
        x += 1
        print(g)
print(x)
~~~

Reported output including port state before and after the loop

~~~text
True
b'Heartbeat: 2053\r\n'
b'Heartbeat: 2054\r\n'
b'Heartbeat: 2055\r\n'
b'Heartbeat: 2056\r\n'
b'Heartbeat: 2057\r\n'
b'Heartbeat: 2058\r\n'
b'Heartbeat: 2059\r\n'
b'Heartbeat: 2060\r\n'
b'Heartbeat: 2061\r\n'
b'Heartbeat: 2062\r\n'
b'Heartbeat: 2063\r\n'
b'Heartbeat: 2064\r\n'
b'Unknown command\r\n'
b'Unknown command\r\n'
14
False
~~~

A heartbeat consumes a read and permits another write before the previous reply is read. Responses can queue. Unknown command means the parser rejected input. Byte loss is possible but unconfirmed. Next compare ERRORS before and after with no intervening reset, and log unexpected lines while waiting for a command reply under a fixed deadline.

## Run 003 — 100,000 PING writes with heartbeat enabled

User ran the same one-line-per-write test with 100,000 iterations. Of 196 nonmatching reads, 106 were numbered heartbeats (3 through 108) and 90 were Unknown command. 99,804 reads matched PONG. The next single read after sending ERRORS returned PONG, confirming a delayed reply. Counts describe reads, not individual command delivery.

Follow-up on COM5 at 115200 baud without clearing counters, reading through the final diagnostic line:

~~~text
Heartbeat: 271
ERRORS
UART Overruns: 0
Buffer Overflows: 618
~~~

The board reported 618 cumulative software byte drops and zero hardware overruns. No immediate pre-run baseline, so the run-specific delta is unknown. Missing bytes can corrupt commands. A heartbeat can let the sender issue another request before the previous PONG is read. Next measure before/after counters and wait for each actual reply with a deadline while recording heartbeats separately.

## Run 004 — 100,000 sequential PING commands with heartbeat disabled

User first sent HEARTBEAT OFF and read its acknowledgement, sent RESET ERRORS and read its acknowledgement, then RESET COUNT and read its acknowledgement. The test loop wrote one PING and read one line before sending the next. It reported 0 mismatches out of 100,000 and printed Working every 10,000 iterations. The first read after sending ERRORS showed only the heading because the test read only one line.

A follow-up query read the complete three-line response:

~~~text
ERRORS
UART Overruns: 0
Buffer Overflows: 0
~~~

This run demonstrates 100,000 exact PONG replies with the heartbeat output disabled and counters reset. Both diagnostic counters were zero at the follow-up read. Combined with Run 003, the evidence points to background heartbeat lines causing the test to issue new PING requests while older PONGs remained unread. This created a burst that filled the software receive queue. It does not establish why Run 003's unknown commands occurred individually, and no per-byte trace exists.


## Run 005 - Heartbeat-aware PING validation

100 PINGs passed with one heartbeat and both counters zero. A subsequent long run timed out during setup and was stopped. Cause unresolved. Later COM5 diagnostics passed one PING and 3,000 sequential requests with 12 heartbeats and both counters zero before and after.

User rerun with heartbeat enabled completed 100,000 PINGs with zero missing PONGs, 417 heartbeat lines inside the loop, zero UART overruns and zero buffer overflows. Two additional heartbeats (395 and 396) consumed setup reads. Both reset acknowledgements appeared during PING index 0. Next match setup acknowledgements explicitly.

## STATUS burst retest with 32 message slots

Flashed saved main.c (SHA256 prefix B8466F04) to NOD_F446RE. COM5 at 115200 with XON/XOFF. Confirmed heartbeat off and reset errors before 50 back-to-back STATUS writes. In 10.094 s, 740 bytes arrived with 2 complete replies, 2 Buffer Overflows lines, 0 Unknown command lines and fragments including HeartbeatSTATUS. ERRORS returned 0 UART overruns and 0 RX buffer overflows. Restored heartbeat. Message queue drops unmeasured because this version increments the counter on invalid length and omits it from ERRORS and RESET ERRORS.

## 50 STATUS burst with message rejection counter (user runs)
- 10.141 s. Setup reads returned heartbeats 20 and 21. ERRORS read stopped after three lines. UART overruns and RX drops zero. Message count unknown.
- 10.172 s. Heartbeat off and reset acknowledged. ERRORS returned zero UART overruns, zero RX drops and 922 rejected message fragments.
- Both runs counted one Buffer Overflows prefix and zero unknown commands. The reported 49 missing is based on that marker. Complete responses were not verified. Each STATUS attempts 20 enqueues including its acknowledgement.

## Manual concatenation — 50 STATUS writes per run
Saved firmware 75DCC699, eight enqueue attempts per STATUS. Both user runs lasted 10.156 s. Script counts Buffer Overflows prefixes, not complete responses.
- Setup reads were heartbeats 27 and 28. UART overruns 0, RX drops 21, queue rejections 268. Script reported 3 markers, 4 unknown, 43 missing.
- Heartbeat off and reset acknowledged. UART overruns 0, RX drops 22, queue rejections 276. Script reported 2 markers, 3 unknown, 45 missing.
Rejection counts cannot be compared directly with the 20-fragment build. Cause of RX drops unconfirmed.

### Python marker change, same firmware
After clearing input and switching to the Message Overflows prefix, both setup acknowledgements arrived. 50 STATUS writes in a 10.187 s test. Four final-line markers, three unknown commands, 43 unaccounted. Zero UART overruns, 22 RX drops and 276 message rejections. Whole replies unverified.

### Priority XON/XOFF with RX and message watermarks
User ran 50 STATUS writes on build 4110108B. Both setup acknowledgements received. In 10.156 s, 4 final-line markers, 4 unknown commands and 42 unaccounted. UART overruns 0, RX drops 18, message rejections 274. Complete replies and sender pause timing unverified.

### Increased RX and message capacity
E316C9A0, RX 128, message queue 64, TX 128. Both setup acknowledgements received. User sent 50 STATUS commands. 10.187 s, 8 ending markers, 0 unknown, 42 unaccounted. UART overruns 0, RX drops 0, message rejections 314. Full replies unverified.

### TX capacity only
F97DEC2A, TX 256. Both setup acknowledgements received. User sent 50 STATUS commands. 10.203 s, 8 ending markers, 0 unknown, 42 unaccounted. UART overruns 0, RX drops 0, message rejections 314. Same counts as TX 128. Complete replies unverified.

### 256 message slots
DFA1CD7E, RX 128, TX 256, 255 usable message slots. Both setup commands acknowledged. User sent 50 STATUS commands. In 10.500 s, 33 final-line markers, 4 unknown commands, 13 unaccounted. UART overruns 0, RX drops 48, message rejections 35. Complete responses and cause of RX drops unverified.
- Repeat 1 (10.516 s) and repeat 2 (10.532 s) both acknowledged setup, counted 33 markers, 3 unknown and 14 unaccounted. Post-burst ERRORS reads each returned Unknown command then three timeouts. Counters unavailable for both. A partial command before ERRORS is possible but unconfirmed.

### XOFF receive measurement
AF342195, user ran 50 STATUS commands in 10.531 s. Both setup commands acknowledged. 29 final-line markers, 1 unknown, 20 unaccounted. UART overruns 0, RX drops 82, message rejections 56. Maximum 363 received bytes between XOFF and XON writes to DR. This measures traffic during a pause request. Host reaction time, peak occupancy and reply completeness remain unverified.

### TEST FLOW with automatic XON/XOFF
7E0A2012, user run. Both setup acknowledgements received. PING sent after 0.5 s. Raw 0x13 preceded PONG (0.016 s), raw 0x11 preceded ERRORS. UART, RX and message errors zero. Maximum 6 bytes after XOFF. All six PING bytes arrived during the pause. Automatic pausing failed in this run. Driver and host receipt timing unverified.

### TEST FLOW without PING
Automatic flow control enabled. Elapsed 0.000 s measured only the TEST FLOW write. After a five-second sleep the ERRORS heading included 0x13 then 0x11. All four counters zero. Control-byte interval unmeasured.

### TEST FLOW control-byte timing
User run with xonxoff=False and no PING. Separate one-byte reads confirmed XOFF then XON, 4.547 s apart. All four counters zero. Timing matches ten 500 ms ticks with a partial first interval. Automatic host pausing remains unverified by this test.

### TEST FLOW control-byte timing with automatic flow control enabled
User run with xonxoff=True and no PING. Both one-byte checks passed, XOFF then XON 4.969 s apart. All four counters zero. Both bytes reached Python as in the 4.547 s disabled run. No transmission attempted during this pause.

### Windows COM5 configuration readback
User ran driver_test.py with Python 3.11. GetCommState returned 1 and BaudRate 115200 both times. With xonxoff=True, fOutX and fInX were 1 and 1. With False, both were 0. Configuration readback passed. Actual transmit pausing remains unresolved.

### Control character readback
User reports XonChar and XoffChar both 0x00 with flow control enabled and disabled. Python 3.11 pySerial source assigns 0x11 and 0x13 respectively. Driver behavior and cause of mismatch unresolved.

### Live COM5 test after confirmed XOFF
Windows usbser, 115200. Heartbeats left on. Read 0x13 before submitting PING in both trials. Seconds from TEST FLOW, enabled PONG 0.594 and XON 4.891, disabled PONG 0.578 and XON 4.656. Sampled fXoffHold stayed 0, fOutX matched settings, both characters read back zero. Max bytes after XOFF rose from 0 to 6 on enabled trial and remained 6. No overruns or queue drops. Automatic pause ineffective on this path.

### Manual XON/XOFF with receiver thread
User confirmed HEARTBEAT OFF via the response queue. Controlled TEST FLOW run passed. Both setup acknowledgements received. can_send false before PING, PONG after 4.453 s, can_send true afterward. UART overruns, RX drops, message rejections and maximum bytes after XOFF all zero. Burst performance untested with manual flow control.

### Manual flow control - 50 STATUS burst
User run passed the marker and error checks. Both setup acknowledgements received. 50 sent, 50 response-ending markers, 0 unexpected, 0 missing in 0.703 s. UART overruns 0, RX drops 0, message rejections 0. Maximum 29 bytes received during a completed XOFF interval. Individual response bodies and repeatability remain unverified.

### Manual flow control - 1,000 STATUS burst
User run passed marker and error checks. Both setup acknowledgements received. 1,000 sent, 1,000 ending markers, 0 unexpected, 0 missing in 13.844 s (72.2 markers/s). UART overruns, RX drops and message rejections all zero. Maximum 40 bytes received in a completed XOFF interval. Full response contents remain unverified.

### Manual flow control - 10,000 STATUS burst
User run passed marker and error checks. Both setup acknowledgements received. 10,000 sent, 10,000 ending markers, 0 unexpected, 0 missing in 139.125 s (71.9 markers/s). UART overruns, RX drops and message rejections all zero. Maximum 40 bytes received in a completed XOFF interval. Full response contents remain unverified.

### Single STATUS response validation
User run passed all nine line checks in order, including CRLF and decimal formatting. Heartbeat output OFF, count 3291, LED AUTO. All three error counts and Max Bytes After XOFF read zero. Full validation across the 10,000-command burst remains pending.

### Full validation of 10,000 STATUS replies
User run passed normalization, invalid input, command length boundaries, recovery and final PING. All 10,000 nine-line replies passed format and counter checks (90,000 lines) in 139.422 s, about 71.7 replies/s. Heartbeat 4014 to 4291. UART overruns, RX drops and message rejections all zero. Maximum 56 bytes received during a completed XOFF interval. Forced message queue saturation remains untested by this run.
