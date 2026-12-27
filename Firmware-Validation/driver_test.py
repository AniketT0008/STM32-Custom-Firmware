import serial
import serial.win32
import ctypes

stm = serial.Serial("COM5", 115200, timeout = 10, xonxoff = True)

handle = stm._port_handle
config = serial.win32.DCB()

x = serial.win32.GetCommState(handle, ctypes.byref(config))

config.XonChar = serial.XON
config.XoffChar = serial.XOFF

y = serial.win32.SetCommState(handle, ctypes.byref(config))


print(x)
print(y)
print()
print(config.BaudRate)
print(config.fOutX)
print(config.fInX)
print(config.XonChar)
print(config.XoffChar)

stm.close()
