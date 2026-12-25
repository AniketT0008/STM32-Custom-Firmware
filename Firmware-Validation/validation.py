import serial.tools.list_ports
import time

def send_command(x):
    x = x+"\r\n"
    stm.write(x.encode("ascii"))

mismatch = 0
heartbeat = 0
pong = 0

stm = serial.Serial("COM5", 115200, timeout=1, xonxoff = True)
time.sleep(1)

stm.write(b"heartbeat on\r\n")
print(stm.readline())

stm.write(b"reset errors\r\n")
print(stm.readline())

stm.write(b"reset count\r\n")
print(stm.readline())

for i in range(100000):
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
    if((i+1) % 10000 == 0):
        print("Completed:", i+1, "Missing:", mismatch)

print("Missing PONGs:", mismatch)
print("Heartbeat lines:", heartbeat)

stm.write(b"ERRORS\r\n")
print(stm.readline())
print(stm.readline())
print(stm.readline())

stm.close()