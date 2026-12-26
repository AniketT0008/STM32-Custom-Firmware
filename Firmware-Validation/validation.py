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


response_count = 0
unexpected_response_count = 0
command_sent = 50

stm = serial.Serial("COM5", 115200, timeout=1, xonxoff = True, write_timeout = 5)
time.sleep(1)
stm.reset_input_buffer()

send_r_command("heartbeat off",1)
send_r_command("reset errors",1)


start = time.monotonic()

for i in range(command_sent):
    send_command("STATUS")

deadline = time.monotonic() + 10

while time.monotonic() < deadline:
    line = r_command()

    if line.startswith(b"Max Bytes After XOFF:"):
        response_count += 1

    elif line == b'Unknown command\r\n':
        unexpected_response_count += 1

    if response_count + unexpected_response_count == command_sent:
        break

elapsed = time.monotonic() - start
print("Elapsed time:", elapsed, "seconds")

send_r_command("ERRORS", 5)

print(f"Commands sent: {command_sent}\n"
      f"Successful responses: {response_count}\n"
      f"Unexpected responses: {unexpected_response_count}\n"
      f"Missing responses: {command_sent - response_count - unexpected_response_count}\n"
      f"Elapsed time: {elapsed:.3f} seconds")

stm.close()