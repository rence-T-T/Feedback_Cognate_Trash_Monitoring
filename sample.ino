// RFID Reader - Sends card UID to Serial
// Requires MFRC522 library
#include <SPI.h>
#include <MFRC522.h>
#define SS_PIN 10
#define RST_PIN 9
MFRC522 rfid(SS_PIN, RST_PIN);
void setup() {
  Serial.begin(9600);
  SPI.begin();
  rfid.PCD_Init();
  
  Serial.println("RFID Reader Ready");
  Serial.println("Scan a card...");
  Serial.println("---");
}
void loop() {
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