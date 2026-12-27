import serial
import threading
import time
import queue

response_queue = queue.Queue()
stop_event = threading.Event()

can_send = threading.Event()
can_send.set()

stm = serial.Serial("COM5", 115200, timeout=0.1, xonxoff=False, write_timeout=10)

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

t1 = threading.Thread(target=receiver)
t1.start()

try:
    send_command("HEARTBEAT OFF")
    print(read_response(5))

    send_command("RESET ERRORS")
    print(read_response(5))

    command_sent = 10000
    actual_sent = 0
    response_count = 0
    unexpected_response_count = 0

    start = time.monotonic()

    for i in range(command_sent):
        if send_command("STATUS"):
            actual_sent += 1
        else:
            break

    deadline = time.monotonic() + 10

    while time.monotonic() < deadline:
        line = read_response(0.1)

        if line.startswith(b"Max Bytes After XOFF:"):
            response_count += 1

        elif line == b"Unknown command\r\n":
            unexpected_response_count += 1

        if response_count + unexpected_response_count == actual_sent:
            break

    elapsed = time.monotonic() - start

    if send_command("ERRORS"):
        for i in range(5):
            print(read_response(5))

    print(f"Commands sent: {actual_sent}")
    print(f"Response markers: {response_count}")
    print(f"Unexpected responses: {unexpected_response_count}")
    print(f"Missing responses: {actual_sent - response_count - unexpected_response_count}")
    print(f"Elapsed time: {elapsed:.3f} seconds")

finally:
    stop_event.set()
    t1.join()
    stm.close()