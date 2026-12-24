import serial.tools.list_ports
x = serial.tools.list_ports.comports()
for i in x:
    print(i.device, i.description, i.vid, i.pid)

stm = serial.Serial("COM5", 115200, timeout=1)

x = 0
print(stm.is_open)

stm.write(b"heartbeat off\r\n")
print(stm.readline())

stm.write(b"reset errors\r\n")
print(stm.readline())

stm.write(b"reset count\r\n")
print(stm.readline())

for i in range(100000):
    stm.write(b"PING\r\n")
    g = stm.readline()
    if(g != b'PONG\r\n'):
        x+= 1
        print(g)
    if(i % 10000 == 0):
        print("Working")

print(x)
stm.write(b"ERRORS\r\n")
print(stm.readline())

stm.close()
print(stm.is_open)