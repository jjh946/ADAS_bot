import serial
import time

# Updated port based on your ls -l result
ser = serial.Serial("/dev/ttyAMA10", baudrate=9600, timeout=1.0)

print("----- Bluetooth Echo Test Start -----")
print("Connect via Bluetooth App and send a message...")

try:
    while True:
        # Check if data is waiting in the buffer
        if ser.in_waiting > 0:
            
            # Read data (Phone -> RPi)
            received_data = ser.readline().decode('utf-8').strip()
            
            if received_data:
                print(f"[From Phone]: {received_data}")
                
                # Send response (RPi -> Phone)
                response = f"OK! RPi received: {received_data}\r\n"
                ser.write(response.encode('utf-8'))
                print(f"[To Phone]: {response.strip()}")

        time.sleep(0.1) 

except KeyboardInterrupt:
    print("Exiting Program.")
    ser.close()
