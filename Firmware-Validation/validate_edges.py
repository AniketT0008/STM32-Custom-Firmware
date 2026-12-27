"""Exercise command boundaries and raw XOFF/XON timing on a NUCLEO-F446RE."""
import argparse
import time

import serial

from validate_burst import check, diagnostics, number, validate_status


def run(port):
    with serial.Serial(port, 115200, timeout=1, write_timeout=2, xonxoff=False) as stm:
        def write(data):
            check(stm.write(data) == len(data), "Short write")

        def read():
            raw = stm.read_until(b"\n", size=512)
            check(raw.endswith(b"\r\n"), f"Missing or malformed line {raw!r}")
            return raw[:-2]

        def expect(data, expected):
            write(data)
            actual = read()
            check(actual == expected, f"{data!r}: expected {expected!r}, got {actual!r}")

        def status():
            write(b"STATUS\r\n")
            lines = [read() for _ in range(9)]
            return validate_status(lines), lines[4]

        stm.reset_input_buffer()
        write(b"HEARTBEAT OFF\r\n")
        for _ in range(10):
            line = read()
            if line == b"HEARTBEAT OFF":
                break
            check(line.startswith(b"Heartbeat: "), f"Unexpected setup line {line!r}")
        else:
            raise TimeoutError("No HEARTBEAT OFF acknowledgement")
        expect(b"RESET ERRORS\r\n", b"Errors reset successfully")
        _, original_mode = status()
        check(original_mode == b"LED MODE: AUTO", "Start in LED AUTO mode")
        expect(b"\r\n\n\rPiNg\r", b"PONG")
        expect(b"PING\n", b"PONG")
        write(b"PI")
        time.sleep(0.05)
        expect(b"NG\r\n", b"PONG")
        expect(b"   \r\n", b"Unknown command")
        expect(b"PING" + b" " * 59 + b"\n", b"PONG")
        for size in (64, 65, 128):
            expect(b"PING" + b"A" * (size - 4) + b"\r\n", b"ERROR: Command too long")
            expect(b"PING\r\n", b"PONG")
        print("PASS: framing, split input, whitespace, lengths 63/64/65/128 and recovery")

        try:
            for command, reply in ((b"  led__On  ", b"LED ON"), (b"LED   off", b"LED OFF")):
                expect(command + b"\r\n", reply)
                check(status()[1] == b"LED MODE: MANUAL", "Expected manual mode")
        finally:
            expect(b"LED AUTO\r\n", b"LED AUTO")
        _, mode = status()
        check(mode == b"LED MODE: AUTO", "Expected automatic mode")
        try:
            expect(b"HEARTBEAT ON\r\n", b"HEARTBEAT ON")
            tick = number(read(), b"Heartbeat: ")
            next_tick = number(read(), b"Heartbeat: ")
            check(next_tick == (tick + 1) % (1 << 32), "Unexpected heartbeat count")
        finally:
            expect(b"HEARTBEAT OFF\r\n", b"HEARTBEAT OFF")
        print("PASS: LED mode transitions and heartbeat output")

        stm.timeout = 6
        write(b"TEST FLOW\r\n")
        check(stm.read(1) == b"\x13", "Expected XOFF")
        start = time.monotonic()
        check(stm.read(1) == b"\x11", "Expected XON")
        elapsed = time.monotonic() - start
        check(4.3 <= elapsed <= 5.3, f"Unexpected pause {elapsed:.3f} s")
        stm.timeout = 1
        expect(b"PING\r\n", b"PONG")
        expect(b"ERRORS\r\n", b"ERRORS")
        peak = diagnostics([read() for _ in range(4)])
        check(peak == 0, f"Unexpected RX during pause: {peak}")
        print(f"PASS: XOFF to XON {elapsed:.3f} s, PING recovered, all counters zero")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM5")
    try:
        run(parser.parse_args().port)
    except (ValueError, OSError) as error:
        raise SystemExit(f"FAIL: {error}")
