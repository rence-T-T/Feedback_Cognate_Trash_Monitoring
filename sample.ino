// RFID Reader with IR Sensor and Piezo Buzzer
// Requires MFRC522 library
#include <SPI.h>
#include <MFRC522.h>

// RFID pins
#define SS_PIN 10
#define RST_PIN 9

// IR Sensor pin (digital input)
#define IR_SENSOR_PIN 2

// Piezo Buzzer pins
#define BUZZER_PIN_1 3
#define BUZZER_PIN_2 4

// Timing constants
#define IR_ACTIVE_THRESHOLD 10000  // 10 seconds in milliseconds

MFRC522 rfid(SS_PIN, RST_PIN);

// IR sensor state tracking
bool irSensorActive = false;
unsigned long irActiveStartTime = 0;
bool buzzerActive = false;

void setup() {
  Serial.begin(9600);
  SPI.begin();
  rfid.PCD_Init();
  
  // Setup IR sensor pin
  pinMode(IR_SENSOR_PIN, INPUT);
  
  // Setup buzzer pins
  pinMode(BUZZER_PIN_1, OUTPUT);
  pinMode(BUZZER_PIN_2, OUTPUT);
  
  // Ensure buzzer is off initially
  digitalWrite(BUZZER_PIN_1, LOW);
  digitalWrite(BUZZER_PIN_2, LOW);
  
  Serial.println("RFID Reader Ready");
  Serial.println("IR Sensor Monitoring Active");
  Serial.println("Scan a card...");
  Serial.println("---");
}

void loop() {
  // Check RFID card
  checkRFID();
  
  // Check IR sensor and control buzzer
  checkIRSensor();
}

void checkRFID() {
  // Look for new cards
  if (!rfid.PICC_IsNewCardPresent()) {
    return;
  }
  
  // Select one of the cards
  if (!rfid.PICC_ReadCardSerial()) {
    return;
  }
  
  // Get the UID
  String uidString = "";
  for (byte i = 0; i < rfid.uid.size; i++) {
    if (rfid.uid.uidByte[i] < 0x10) {
      uidString += "0";
    }
    uidString += String(rfid.uid.uidByte[i], HEX);
    if (i < rfid.uid.size - 1) {
      uidString += ":";
    }
  }
  uidString.toUpperCase();
  
  // Send to serial
  Serial.print("CARD_UID:");
  Serial.println(uidString);
  
  // Halt PICC
  rfid.PICC_HaltA();
  // Stop encryption on PCD
  rfid.PCD_StopCrypto1();
  
  delay(1000);  // Prevent multiple reads
}

void checkIRSensor() {
  // Read IR sensor (assuming LOW = object detected, HIGH = no object)
  // Adjust if your sensor works differently
  bool currentIRState = digitalRead(IR_SENSOR_PIN);
  
  // If IR sensor detects something (is active)
  if (currentIRState == LOW) {
    // If this is a new detection, record start time
    if (!irSensorActive) {
      irSensorActive = true;
      irActiveStartTime = millis();
      Serial.println("IR Sensor: Object detected");
    }
    
    // Check if IR has been active for 10 seconds
    unsigned long activeTime = millis() - irActiveStartTime;
    if (activeTime >= IR_ACTIVE_THRESHOLD && !buzzerActive) {
      // Activate buzzer
      activateBuzzer();
      buzzerActive = true;
      Serial.println("Buzzer: Activated (IR active for 10+ seconds)");
    }
  } 
  else {
    // IR sensor is inactive
    if (irSensorActive) {
      irSensorActive = false;
      Serial.println("IR Sensor: Clear");
    }
    
    // Deactivate buzzer
    if (buzzerActive) {
      deactivateBuzzer();
      buzzerActive = false;
      Serial.println("Buzzer: Deactivated");
    }
  }
}

void activateBuzzer() {
  // Generate tone on buzzer
  // You can use tone() function or manual digitalWrite
  tone(BUZZER_PIN_1, 1000);  // 1000 Hz tone
  // Alternative manual method:
  // digitalWrite(BUZZER_PIN_1, HIGH);
  // digitalWrite(BUZZER_PIN_2, LOW);
}

void deactivateBuzzer() {
  // Turn off buzzer
  noTone(BUZZER_PIN_1);
  digitalWrite(BUZZER_PIN_1, LOW);
  digitalWrite(BUZZER_PIN_2, LOW);
}