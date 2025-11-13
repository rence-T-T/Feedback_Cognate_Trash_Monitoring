import serial
import time
from datetime import datetime

# Configuration
SERIAL_PORT = 'COM8'  # Change this to your Arduino port (COM3, COM4, etc. on Windows or /dev/ttyUSB0, /dev/ttyACM0 on Linux/Mac)
BAUD_RATE = 9600

def read_rfid():
    """Read RFID card UIDs and monitor IR sensor status from Arduino via serial communication"""
    try:
        # Open serial connection
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Connected to {SERIAL_PORT} at {BAUD_RATE} baud")
        
        # Wait for Arduino to initialize
        time.sleep(2)
        
        print("RFID Reader and IR Sensor Monitor Active")
        print("-" * 40)
        
        while True:
            # Read line from serial
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8').strip()
                
                # Check if it's a card UID (new format)
                if "CARD DETECTED! UID:" in line:
                    uid = line.split("CARD DETECTED! UID:")[1].strip()
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    print(f"\n[{timestamp}] RFID CARD SCANNED")
                    print(f"  UID: {uid}")
                    print(f"  Buzzer: Playing 1-second beep")
                    print("-" * 40)
                    
                    # You can process the UID here
                    # For example:
                    # - Store it in a database
                    # - Trigger an action (unlock door, log attendance, etc.)
                    # - Check against authorized UIDs
                    # process_card_uid(uid)
                
                # Check for IR sensor status
                elif "IR Sensor: Object detected" in line:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{timestamp}] IR Sensor: Object detected (10-second timer started)")
                
                elif "IR Sensor: Clear" in line:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{timestamp}] IR Sensor: Clear (timer reset)")
                
                elif "Buzzer: Activated" in line:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{timestamp}] ⚠️  ALERT: Buzzer activated (object present for 10+ seconds)")
                
                elif "Buzzer: Deactivated" in line:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{timestamp}] Buzzer deactivated")
                
                # Check for MFRC522 diagnostics
                elif "MFRC522 Version:" in line:
                    print(f"RFID Reader: {line}")
                
                elif "WARNING: Communication failure" in line:
                    print(f"⚠️  {line}")
                
                # Print other messages from Arduino
                elif line:
                    print(line)
    
    except serial.SerialException as e:
        print(f"Error: {e}")
        print("\nTroubleshooting:")
        print("1. Arduino is connected")
        print("2. Correct port is specified (try 'COM3', 'COM4', etc.)")
        print("3. No other program is using the serial port")
        print("4. Arduino drivers are installed")
    
    except KeyboardInterrupt:
        print("\n\nProgram stopped by user")
    
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("Serial connection closed")

def process_card_uid(uid):
    """
    Process the detected RFID card UID
    Add your custom logic here
    """
    # Example: Check if UID is authorized
    authorized_cards = [
        "AB:CD:EF:12",
        "12:34:56:78",
        # Add your authorized UIDs here
    ]
    
    if uid in authorized_cards:
        print(f"  Status: ✓ AUTHORIZED")
        # Trigger authorized action (unlock door, etc.)
    else:
        print(f"  Status: ✗ UNAUTHORIZED")
        # Log unauthorized access attempt

if __name__ == "__main__":
    print("=" * 40)
    print("RFID Reader & IR Sensor Monitor")
    print("=" * 40)
    print()
    read_rfid()