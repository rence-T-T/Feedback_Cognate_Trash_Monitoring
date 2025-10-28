import serial
import time

# Configuration
SERIAL_PORT = 'COM8'  # Change this to your Arduino port (COM3, COM4, etc. on Windows or /dev/ttyUSB0, /dev/ttyACM0 on Linux/Mac)
BAUD_RATE = 9600

def read_rfid():
    """Read RFID card UIDs from Arduino via serial communication"""
    try:
        # Open serial connection
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Connected to {SERIAL_PORT} at {BAUD_RATE} baud")
        
        # Wait for Arduino to initialize
        time.sleep(2)
        
        print("Waiting for RFID cards...")
        print("-" * 40)
        
        while True:
            # Read line from serial
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8').strip()
                
                # Check if it's a card UID
                if line.startswith("CARD_UID:"):
                    uid = line.split("CARD_UID:")[1]
                    print(f"Card detected! UID: {uid}")
                    
                    # You can process the UID here
                    # For example, store it in a database, trigger an action, etc.
                    
                else:
                    # Print other messages from Arduino
                    print(line)
    
    except serial.SerialException as e:
        print(f"Error: {e}")
        print("Make sure:")
        print("1. Arduino is connected")
        print("2. Correct port is specified")
        print("3. No other program is using the serial port")
    
    except KeyboardInterrupt:
        print("\nProgram stopped by user")
    
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("Serial connection closed")

if __name__ == "__main__":
    read_rfid()