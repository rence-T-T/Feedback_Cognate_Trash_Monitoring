import serial
import time

# Configure the serial port
# Change 'COM3' to your Arduino's port (e.g., 'COM3' on Windows, '/dev/ttyUSB0' on Linux, '/dev/cu.usbserial' on Mac)
SERIAL_PORT = 'COM6'  # Change this to your port
BAUD_RATE = 9600

try:
    # Open serial connection
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)  # Wait for Arduino to reset
    
    print("Connected to Arduino on", SERIAL_PORT)
    print("Reading IR sensor data... (Press Ctrl+C to stop)")
    print("-" * 40)
    
    # Read data continuously
    while True:
        if ser.in_waiting > 0:
            # Read line from serial port
            line = ser.readline().decode('utf-8').strip()
            
            # Print the IR sensor reading
            print(f"IR Sensor: {line}")
            
            # Optional: Process the data
            if line.isdigit():
                value = int(line)
                if value == 0:
                    print("  → Object detected!")
                else:
                    print("  → No object")

except serial.SerialException as e:
    print(f"Error: Could not open serial port {SERIAL_PORT}")
    print(f"Details: {e}")
    print("\nMake sure:")
    print("1. Arduino is connected")
    print("2. Correct port is specified")
    print("3. Arduino IDE Serial Monitor is closed")
    
except KeyboardInterrupt:
    print("\n\nStopping...")
    
finally:
    if 'ser' in locals() and ser.is_open:
        ser.close()
        print("Serial port closed")