import serial
import time
import mysql.connector
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk
import threading

# Configuration
SERIAL_PORT = 'COM8'
BAUD_RATE = 9600

# MySQL Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'password',
    'database': 'FeedbackProj'
}

# Global variables
current_rfid = None
trash_count = 0
last_rfid_time = None
TIMEOUT_SECONDS = 10
ir_sensor_active = False

class RegistrationGUI:
    def __init__(self):
        self.window = None
        self.result = None
        
    def show_registration(self, rfid_uid):
        """Show registration GUI for new RFID"""
        self.window = tk.Tk()
        self.window.title("New RFID Registration")
        self.window.geometry("400x200")
        self.window.configure(bg='#f0f0f0')
        
        # Center the window
        self.window.eval('tk::PlaceWindow . center')
        
        # Title
        title = tk.Label(
            self.window, 
            text="New RFID Detected!", 
            font=('Arial', 16, 'bold'),
            bg='#f0f0f0'
        )
        title.pack(pady=10)
        
        # RFID UID display
        uid_label = tk.Label(
            self.window,
            text=f"RFID UID: {rfid_uid}",
            font=('Arial', 10),
            bg='#f0f0f0'
        )
        uid_label.pack(pady=5)
        
        # Student name input
        name_frame = tk.Frame(self.window, bg='#f0f0f0')
        name_frame.pack(pady=10)
        
        tk.Label(name_frame, text="Student Name:", bg='#f0f0f0').pack(side=tk.LEFT, padx=5)
        self.name_entry = tk.Entry(name_frame, width=30)
        self.name_entry.pack(side=tk.LEFT)
        self.name_entry.focus()
        
        # Buttons
        button_frame = tk.Frame(self.window, bg='#f0f0f0')
        button_frame.pack(pady=20)
        
        register_btn = tk.Button(
            button_frame,
            text="Register",
            command=self.register,
            bg='#4CAF50',
            fg='white',
            width=10,
            font=('Arial', 10, 'bold')
        )
        register_btn.pack(side=tk.LEFT, padx=5)
        
        cancel_btn = tk.Button(
            button_frame,
            text="Cancel",
            command=self.cancel,
            bg='#f44336',
            fg='white',
            width=10,
            font=('Arial', 10, 'bold')
        )
        cancel_btn.pack(side=tk.LEFT, padx=5)
        
        # Bind Enter key to register
        self.window.bind('<Return>', lambda e: self.register())
        
        self.window.protocol("WM_DELETE_WINDOW", self.cancel)
        self.window.mainloop()
        
        return self.result
    
    def register(self):
        """Handle registration"""
        student_name = self.name_entry.get().strip()
        if student_name:
            self.result = student_name
            self.window.destroy()
        else:
            messagebox.showwarning("Invalid Input", "Please enter a student name")
    
    def cancel(self):
        """Cancel registration"""
        self.result = None
        self.window.destroy()

class TrashTracker:
    def __init__(self):
        self.db = None
        self.connect_db()
        self.ensure_anonymous_user()
        
    def connect_db(self):
        """Connect to MySQL database"""
        try:
            self.db = mysql.connector.connect(**DB_CONFIG)
            print("✓ Connected to MySQL database")
        except mysql.connector.Error as e:
            print(f"✗ Error connecting to database: {e}")
            exit(1)
    
    def ensure_anonymous_user(self):
        """Ensure anonymous user exists with ID 0"""
        cursor = self.db.cursor()
        try:
            # Check if anonymous user exists
            cursor.execute("SELECT student_id FROM users WHERE student_id = 0")
            if not cursor.fetchone():
                cursor.execute("""
                    INSERT INTO users (student_id, student_name, status) 
                    VALUES (0, 'Anonymous', 'anonymous')
                """)
                self.db.commit()
                print("✓ Anonymous user created")
        except mysql.connector.Error as e:
            print(f"Error creating anonymous user: {e}")
        finally:
            cursor.close()
    
    def get_user_by_rfid(self, rfid_uid):
        """Get user information by RFID UID"""
        cursor = self.db.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT u.student_id, u.student_name, u.status
                FROM rfid_tags r
                JOIN users u ON r.user_id = u.student_id
                WHERE r.rfid_uid = %s AND r.status = 'assigned'
            """, (rfid_uid,))
            return cursor.fetchone()
        finally:
            cursor.close()
    
    def register_new_rfid(self, rfid_uid, student_name):
        """Register a new RFID tag and user"""
        cursor = self.db.cursor()
        try:
            # Create new user
            cursor.execute("""
                INSERT INTO users (student_name, status)
                VALUES (%s, 'registered')
            """, (student_name,))
            user_id = cursor.lastrowid
            
            # Assign RFID tag
            cursor.execute("""
                INSERT INTO rfid_tags (rfid_uid, user_id, is_assigned, assigned_date, status)
                VALUES (%s, %s, TRUE, NOW(), 'assigned')
            """, (rfid_uid, user_id))
            
            self.db.commit()
            print(f"✓ Registered new user: {student_name} (ID: {user_id}) with RFID: {rfid_uid}")
            return user_id
        except mysql.connector.Error as e:
            self.db.rollback()
            print(f"✗ Error registering new RFID: {e}")
            return None
        finally:
            cursor.close()
    
    def calculate_points(self, trash_count):
        """Calculate points based on trash count"""
        # Simple point system: 10 points per item
        return trash_count * 10
    
    def record_disposal(self, student_id, student_name, status, trash_count):
        """Record trash disposal in database"""
        cursor = self.db.cursor()
        try:
            points = self.calculate_points(trash_count)
            
            # Insert disposal record
            cursor.execute("""
                INSERT INTO disposal_records 
                (student_id, student_name, status, trash_collected, points_earned)
                VALUES (%s, %s, %s, %s, %s)
            """, (student_id, student_name, status, trash_count, points))
            
            # Insert event record
            cursor.execute("""
                INSERT INTO events 
                (user_id, event_type, quantity, points_awarded)
                VALUES (%s, 'disposal', %s, %s)
            """, (student_id if student_id else 0, trash_count, points))
            
            self.db.commit()
            
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n{'='*50}")
            print(f"[{timestamp}] DISPOSAL RECORDED")
            print(f"  Student: {student_name} ({status})")
            print(f"  Trash Count: {trash_count}")
            print(f"  Points Earned: {points}")
            print(f"{'='*50}\n")
            
        except mysql.connector.Error as e:
            self.db.rollback()
            print(f"✗ Error recording disposal: {e}")
        finally:
            cursor.close()
    
    def close(self):
        """Close database connection"""
        if self.db:
            self.db.close()
            print("Database connection closed")

def process_disposal(tracker, rfid_uid, trash_count):
    """Process trash disposal for a given RFID"""
    global current_rfid, last_rfid_time
    
    if trash_count == 0:
        return
    
    # Get user by RFID
    user = tracker.get_user_by_rfid(rfid_uid)
    
    if user:
        # Registered user
        tracker.record_disposal(
            user['student_id'],
            user['student_name'],
            user['status'],
            trash_count
        )
    else:
        # Unregistered RFID - show registration GUI
        print(f"\n⚠️  Unregistered RFID detected: {rfid_uid}")
        print("Opening registration window...")
        
        gui = RegistrationGUI()
        student_name = gui.show_registration(rfid_uid)
        
        if student_name:
            # Register new user
            user_id = tracker.register_new_rfid(rfid_uid, student_name)
            if user_id:
                tracker.record_disposal(user_id, student_name, 'registered', trash_count)
        else:
            # Cancelled registration - treat as anonymous
            print("Registration cancelled - recording as anonymous")
            tracker.record_disposal(0, 'Anonymous', 'anonymous', trash_count)

def process_anonymous_disposal(tracker, trash_count):
    """Process anonymous trash disposal"""
    if trash_count == 0:
        return
    
    tracker.record_disposal(0, 'Anonymous', 'anonymous', trash_count)

def read_rfid_and_track():
    """Main function to read RFID and track trash"""
    global current_rfid, trash_count, last_rfid_time, ir_sensor_active
    
    tracker = TrashTracker()
    
    try:
        # Open serial connection
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"✓ Connected to {SERIAL_PORT} at {BAUD_RATE} baud")
        
        # Wait for Arduino to initialize
        time.sleep(2)
        
        print("\n" + "="*50)
        print("RFID Trash Tracking System Active")
        print("="*50)
        print("Waiting for RFID cards and trash disposal...")
        print("-" * 50)
        
        while True:
            # Check timeout for current RFID session
            if current_rfid and last_rfid_time:
                elapsed = time.time() - last_rfid_time
                if elapsed >= TIMEOUT_SECONDS:
                    # Timeout reached - process disposal
                    print(f"\n⏱️  Timeout reached for RFID: {current_rfid}")
                    process_disposal(tracker, current_rfid, trash_count)
                    current_rfid = None
                    trash_count = 0
                    last_rfid_time = None
            
            # Read from serial
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8').strip()
                
                # RFID card detected
                if "CARD DETECTED! UID:" in line:
                    new_rfid = line.split("CARD DETECTED! UID:")[1].strip()
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    print(f"\n[{timestamp}] 📱 RFID SCANNED: {new_rfid}")
                    
                    # If there's a previous RFID session, process it first
                    if current_rfid and current_rfid != new_rfid:
                        print(f"  Processing previous session for: {current_rfid}")
                        process_disposal(tracker, current_rfid, trash_count)
                        trash_count = 0
                    
                    # Start new session
                    current_rfid = new_rfid
                    last_rfid_time = time.time()
                    print(f"  Session started - waiting for trash disposal...")
                
                # IR Sensor - object detected (trash placed)
                elif "IR Sensor: Object detected" in line:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    if current_rfid:
                        trash_count += 1
                        last_rfid_time = time.time()  # Reset timeout
                        print(f"[{timestamp}] 🗑️  Trash detected for {current_rfid} (Count: {trash_count})")
                    else:
                        # Anonymous disposal
                        print(f"[{timestamp}] 🗑️  Anonymous trash detected")
                        process_anonymous_disposal(tracker, 1)
                    
                    ir_sensor_active = True
                
                elif "IR Sensor: Clear" in line:
                    ir_sensor_active = False
                
                # Bin full alert
                elif "Buzzer: Activated" in line:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"\n[{timestamp}] ⚠️  ALERT: BIN FULL - Please empty the bin!")
                    
                    # Record bin_full event
                    cursor = tracker.db.cursor()
                    try:
                        cursor.execute("""
                            INSERT INTO events (user_id, event_type, quantity, points_awarded)
                            VALUES (0, 'bin_full', 0, 0)
                        """)
                        tracker.db.commit()
                    except mysql.connector.Error as e:
                        print(f"Error recording bin_full event: {e}")
                    finally:
                        cursor.close()
                
                elif "Buzzer: Deactivated" in line:
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{timestamp}] ✓ Bin cleared")
                
                # Print other Arduino messages
                elif line and not line.startswith("---"):
                    print(line)
    
    except serial.SerialException as e:
        print(f"✗ Serial Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check Arduino connection")
        print("2. Verify correct COM port")
        print("3. Close other programs using the serial port")
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Program stopped by user")
    
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()
        tracker.close()
        print("System shutdown complete")

if __name__ == "__main__":
    print("="*50)
    print("RFID Trash Tracking System")
    print("="*50)
    print()
    read_rfid_and_track()