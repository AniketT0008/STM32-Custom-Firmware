"""Run with Python 3.11 and pySerial. Leaves heartbeat output off."""
import argparse
import queue
import threading
import time
import serial


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(line, prefix):
    check(line.startswith(prefix), f"Expected {prefix!r}, got {line!r}")
    digits = line[len(prefix):]
    check(1 <= len(digits) <= 10 and digits.isdigit(), f"Bad number: {line!r}")
    value = int(digits)
    check(value <= 0xffffffff, f"Counter out of range: {line!r}")
    return value


def diagnostics(lines):
    names = (b"UART Overruns: ", b"Buffer Overflows: ",
             b"Message Overflows: ", b"Max Bytes After XOFF: ")
    values = [number(line, name) for line, name in zip(lines, names, strict=True)]
    check(not any(values[:3]), f"Nonzero error counters: {values}")
    return values[3]


def validate_status(lines):
    check(len(lines) == 9, "Expected nine lines")
    check(lines[:3] == [b"STATUS", b"SYSTEM STATUS", b"Heartbeat: OFF"],
          f"Unexpected header: {lines[:3]!r}")
    count = number(lines[3], b"Heartbeat: ")
    check(lines[4] in (b"LED MODE: AUTO", b"LED MODE: MANUAL"),
          f"Unexpected LED mode: {lines[4]!r}")
    diagnostics(lines[5:])
    return count


def run(port, count):
    responses = queue.Queue()
    can_send = threading.Event()
    can_send.set()
    stop = threading.Event()
    with serial.Serial(port, 115200, timeout=0.1, write_timeout=10,
                       xonxoff=False) as stm:
        def receiver():
            line = bytearray()
            try:
                while not stop.is_set():
                    byte = stm.read(1)
                    if byte == b"\x13":
                        can_send.clear()
                    elif byte == b"\x11":
                        can_send.set()
                    elif byte:
                        line.extend(byte)
                        check(len(line) <= 512, "Unterminated response")
                        if byte == b"\n":
                            responses.put(bytes(line))
                            line.clear()
            except Exception as exc:
                responses.put(exc)
                stop.set()
                can_send.set()

        def send(command):
            if not can_send.wait(10):
                raise TimeoutError("XON did not arrive within 10 seconds")
            check(not stop.is_set(), "Receiver stopped")
            data = command + b"\r\n"
            check(stm.write(data) == len(data), "Incomplete serial write")

        def read(deadline):
            try:
                raw = responses.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                raise TimeoutError("Expected another response line") from None
            if isinstance(raw, Exception):
                raise raw
            check(raw.endswith(b"\r\n"), f"Bad line ending: {raw!r}")
            return raw[:-2]

        def expect(command, expected, allow_heartbeat=False):
            send(command)
            deadline = time.monotonic() + 5
            while True:
                line = read(deadline)
                if allow_heartbeat and line.startswith(b"Heartbeat: "):
                    continue
                check(line == expected, f"{command!r}: expected {expected!r}, got {line!r}")
                return

        stm.reset_input_buffer()
        thread = threading.Thread(target=receiver)
        thread.start()
        sent = valid = 0
        try:
            expect(b"HEARTBEAT OFF", b"HEARTBEAT OFF", True)
            expect(b"RESET ERRORS", b"Errors reset successfully")
            expect(b"  pInG  ", b"PONG")
            expect(b"INVALID", b"Unknown command")
            expect(b"PING", b"PONG")
            expect(b"A" * 63, b"Unknown command")
            expect(b"A" * 64 + b"PING", b"ERROR: Command too long")
            expect(b"PING", b"PONG")
            print("Normalization, length limits and recovery passed")

            start = time.monotonic()
            for _ in range(count):
                send(b"STATUS")
                sent += 1
                if sent % 1000 == 0:
                    print(f"Sent {sent}/{count}", flush=True)

            first = last = None
            for index in range(sent):
                deadline = time.monotonic() + 10
                lines = []
                try:
                    for _ in range(9):
                        lines.append(read(deadline))
                    last = validate_status(lines)
                except (ValueError, TimeoutError) as exc:
                    raise ValueError(f"Response {index + 1}: {exc}. Received {lines!r}") from exc
                if first is None:
                    first = last
                valid += 1

            elapsed = time.monotonic() - start
            send(b"ERRORS")
            deadline = time.monotonic() + 5
            header = read(deadline)
            check(header == b"ERRORS", f"Unexpected trailing response: {header!r}")
            errors = [read(deadline) for _ in range(4)]
            for line in errors:
                print(line.decode("ascii"))
            diagnostics(errors)
            expect(b"PING", b"PONG")
            print(f"PASS: {valid}/{sent} complete replies, {valid * 9} lines")
            print(f"Heartbeat {first} -> {last}. Burst and validation: {elapsed:.3f} s")
        except Exception:
            print(f"Stopped at first failure. STATUS sent: {sent}, fully validated: {valid}")
            raise
        finally:
            stop.set()
            thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default="COM5")
    parser.add_argument("--count", type=int, default=10000)
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    try:
        run(args.port, args.count)
    except (ValueError, OSError) as error:
        raise SystemExit(f"FAIL: {error}")
