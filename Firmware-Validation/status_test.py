import serial
import threading
import time
import queue


response_queue = queue.Queue()
stop_event = threading.Event()

can_send = threading.Event()
can_send.set()


stm = serial.Serial(
    "COM5",
    115200,
    timeout=0.1,
    xonxoff=False,
    write_timeout=10
)


def send_command(x):
    x = x + "\r\n"

    if can_send.wait(timeout=10):
        stm.write(x.encode("ascii"))
        return True
    else:
        print("Flow control timeout")
        return False


def receiver():
    line = b""

    while not stop_event.is_set():
        byte = stm.read(1)

        if byte == b"":
            continue

        elif byte == b'\x13':
            can_send.clear()

        elif byte == b'\x11':
            can_send.set()

        else:
            line += byte

            if byte == b'\n':
                response_queue.put(line)
                line = b""


def read_response(timeout):
    try:
        return response_queue.get(timeout=timeout)
    except queue.Empty:
        return b""


def validate_number(line, prefix):
    return (
        line.startswith(prefix)
        and line.endswith(b'\r\n')
        and line.removeprefix(prefix).removesuffix(b'\r\n').isdigit()
    )


def validate_status(lines):

    if len(lines) != 9:
        return False

    return (
        lines[0] == b"STATUS\r\n"
        and lines[1] == b"SYSTEM STATUS\r\n"
        and lines[2] == b"Heartbeat: OFF\r\n"
        and validate_number(lines[3], b"Heartbeat: ")
        and lines[4] in (
            b"LED MODE: AUTO\r\n",
            b"LED MODE: MANUAL\r\n"
        )
        and validate_number(lines[5], b"UART Overruns: ")
        and validate_number(lines[6], b"Buffer Overflows: ")
        and validate_number(lines[7], b"Message Overflows: ")
        and validate_number(lines[8], b"Max Bytes After XOFF: ")
    )


t1 = threading.Thread(target=receiver)
t1.start()

try:
    send_command("HEARTBEAT OFF")
    print(read_response(5))

    send_command("RESET ERRORS")
    print(read_response(5))

    send_command("STATUS")

    lines = []

    for i in range(9):
        line = read_response(2)
        print(line)
        lines.append(line)

    if validate_status(lines):
        print("\nSTATUS validation PASSED")
    else:
        print("\nSTATUS validation FAILED")

finally:
    stop_event.set()
    t1.join()
    stm.close()