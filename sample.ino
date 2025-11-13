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

// RFID buzzer feedback tracking
bool rfidBuzzerActive = false;
unsigned long rfidBuzzerStartTime = 0;

void setup() {
  Serial.begin(9600);
  
  // Wait for serial to be ready
  while (!Serial && millis() < 3000);
  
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
  
  // Show RFID reader version
  byte v = rfid.PCD_ReadRegister(rfid.VersionReg);
  Serial.print("MFRC522 Version: 0x");
  Serial.println(v, HEX);
  
  if (v == 0x00 || v == 0xFF) {
    Serial.println("WARNING: Communication failure with RFID reader!");
    Serial.println("Check wiring connections:");
    Serial.println("  SDA -> Pin 10");
    Serial.println("  SCK -> Pin 13");
    Serial.println("  MOSI -> Pin 11");
    Serial.println("  MISO -> Pin 12");
    Serial.println("  RST -> Pin 9");
    Serial.println("  GND -> GND");
    Serial.println("  3.3V -> 3.3V");
  }
  
  Serial.println("Scan a card...");
  Serial.println("---");
}

void loop() {
  // Check RFID card
  checkRFID();
  
  // Check IR sensor and control buzzer
  checkIRSensor();
  
  // Handle RFID buzzer timing (non-blocking)
  if (rfidBuzzerActive) {
    if (millis() - rfidBuzzerStartTime >= 1000) {
      noTone(BUZZER_PIN_1);
      digitalWrite(BUZZER_PIN_1, LOW);
      rfidBuzzerActive = false;
    }
  }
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
  
  // Display UID
  Serial.print("CARD DETECTED! UID: ");
  Serial.println(uidString);
  
  // Play buzzer for 1 second (non-blocking)
  if (!rfidBuzzerActive) {
    tone(BUZZER_PIN_1, 2000);  // 2000 Hz tone for RFID feedback
    rfidBuzzerActive = true;
    rfidBuzzerStartTime = millis();
  }
  
  // Halt PICC
  rfid.PICC_HaltA();
  // Stop encryption on PCD
  rfid.PCD_StopCrypto1();
}

void checkIRSensor() {
  // Read IR sensor (INVERTED: HIGH = object detected, LOW = no object)
  bool currentIRState = digitalRead(IR_SENSOR_PIN);
  
  // If IR sensor detects something (HIGH instead of LOW)
  if (currentIRState == HIGH) {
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
    // IR sensor is inactive (LOW = clear)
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
  // Generate tone on buzzer (different frequency from RFID beep)
  tone(BUZZER_PIN_1, 1000);  // 1000 Hz tone for IR alert
}

void deactivateBuzzer() {
  // Turn off buzzer (only if not playing RFID feedback)
  if (!rfidBuzzerActive) {
    noTone(BUZZER_PIN_1);
  }
  digitalWrite(BUZZER_PIN_1, LOW);
  digitalWrite(BUZZER_PIN_2, LOW);
}