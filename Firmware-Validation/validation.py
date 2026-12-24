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