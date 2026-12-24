import serial.tools.list_ports
import time

mismatch = 0
heartbeat = 0
pong = 0

stm = serial.Serial("COM5", 115200, timeout=1)

stm.write(b"heartbeat on\r\n")
print(stm.readline())

stm.write(b"reset errors\r\n")
print(stm.readline())

stm.write(b"reset count\r\n")
print(stm.readline())

for i in range(100):
    line = ""
    pong = 0
    stm.write(b"PING\r\n")
    deadline = time.monotonic() + 1.0

    while time.monotonic() < deadline and pong == 0:
        line = stm.readline()
        if line == b'PONG\r\n':
            pong += 1
        elif b"Heartbeat:" in line:
            heartbeat += 1
        elif line == b"":
            break
        else:
            print("PONG: ", i, " ", line)

    if line != b'PONG\r\n':
        mismatch += 1

print("Missing PONGs:", mismatch)
print("Heartbeat lines:", heartbeat)

stm.write(b"ERRORS\r\n")
print(stm.readline())
print(stm.readline())

stm.close()