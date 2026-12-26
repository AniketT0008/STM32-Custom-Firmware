import serial.tools.list_ports
import time

def send_command(x):
    x = x+"\r\n"
    stm.write(x.encode("ascii"))

def r_command():
    return stm.readline()

def rp_command(x):
    for i in range(x):
        print(r_command())

def send_r_command(x, y):
    send_command(x)
    rp_command(y)

stm = serial.Serial("COM5", 115200, timeout=10, xonxoff = True, write_timeout = 10)
send_r_command("HEARTBEAT OFF", 1)
send_r_command("RESET ERRORS", 1)
time.sleep(0.5)
stm.reset_input_buffer()
time.sleep(0.5)

send_command("TEST FLOW")
print(stm.read(1) == b'\x13')
start = time.monotonic()
print(stm.read(1) == b'\x11')
elapsed = time.monotonic() - start

send_r_command("ERRORS",5)
print(f"Elapsed time: {elapsed:.3f} seconds")
stm.close()