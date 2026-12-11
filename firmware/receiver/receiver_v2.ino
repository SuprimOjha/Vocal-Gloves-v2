#include <SPI.h>
#include <RF24.h>

// Vocal Gloves V2 - USB RECEIVER
// Arduino Nano + nRF24L01. USB serial output is consumed by Python.
// DFPlayer is intentionally not initialized in this gaming firmware.

RF24 radio(9, 10);
const byte RADIO_ADDRESS[6] = "VOC01";

const byte PACKET_MOTION = 1;
const byte PACKET_MASTER = 2;
const byte HAND_LEFT = 1;
const byte HAND_RIGHT = 2;

struct __attribute__((packed)) MotionPacket {
  byte type;
  byte handID;
  byte sequence;
  int16_t pitchCentiDeg;
  int16_t rollCentiDeg;
};

MotionPacket packet;

struct HandState {
  float pitch;
  float roll;
  unsigned long lastSeen;
  byte lastSequence;
  bool received;
};

HandState leftHand = {0, 0, 0, 0, false};
HandState rightHand = {0, 0, 0, 0, false};

bool gameEnabled = true;
unsigned long lastOutputMs = 0;
unsigned long lastStatusMs = 0;

const unsigned long HAND_TIMEOUT_MS = 180;
const unsigned long OUTPUT_INTERVAL_MS = 20;

void readRadio() {
  while (radio.available()) {
    // All transmitters use the same fixed-size MotionPacket payload.
    radio.read(&packet, sizeof(packet));

    if (packet.handID != HAND_LEFT && packet.handID != HAND_RIGHT) continue;

    if (packet.type == PACKET_MASTER && packet.handID == HAND_LEFT) {
      gameEnabled = (packet.pitchCentiDeg != 0);
      continue;
    }

    if (packet.type != PACKET_MOTION) continue;

    HandState *hand = (packet.handID == HAND_LEFT) ? &leftHand : &rightHand;
    hand->pitch = packet.pitchCentiDeg / 100.0f;
    hand->roll = packet.rollCentiDeg / 100.0f;
    hand->lastSeen = millis();
    hand->lastSequence = packet.sequence;
    hand->received = true;
  }
}

void printMotionFrame() {
  unsigned long now = millis();

  bool leftFresh = leftHand.received && (now - leftHand.lastSeen <= HAND_TIMEOUT_MS);
  bool rightFresh = rightHand.received && (now - rightHand.lastSeen <= HAND_TIMEOUT_MS);

  // The right glove is sufficient for the Telekinesis Lab. When the left
  // glove is absent, emit neutral left-hand values. If the left glove is
  // present, its master switch can still pause the dual-glove game stream.
  if (!rightFresh || (leftFresh && !gameEnabled)) return;
  if (now - lastOutputMs < OUTPUT_INTERVAL_MS) return;

  lastOutputMs = now;

  // Strict JSON Lines protocol consumed by vocal_gloves_game.py.
  Serial.print(F("{\"type\":\"motion\",\"left\":{\"roll\":"));
  Serial.print(leftFresh ? leftHand.roll : 0.0f, 2);
  Serial.print(F(",\"pitch\":"));
  Serial.print(leftFresh ? leftHand.pitch : 0.0f, 2);
  Serial.print(F("},\"right\":{\"roll\":"));
  Serial.print(rightHand.roll, 2);
  Serial.print(F(",\"pitch\":"));
  Serial.print(rightHand.pitch, 2);
  Serial.println(F("}}"));
}

void printStatus() {
  unsigned long now = millis();
  if (now - lastStatusMs < 1000) return;
  lastStatusMs = now;

  // Keep status off the data serial port: Python expects JSON lines only.
  // The status LED is the simple indication; serial stream remains machine-readable.
  digitalWrite(LED_BUILTIN, gameEnabled ? HIGH : LOW);
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LOW);

  Serial.begin(115200);
  delay(300);

  if (!radio.begin()) {
    // No non-JSON text is written to USB serial; the Python bridge times out safely.
    while (true) {
      digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
      delay(200);
    }
  }

  radio.setChannel(100);
  radio.setDataRate(RF24_250KBPS);
  radio.setPALevel(RF24_PA_LOW);
  radio.setAutoAck(true);
  radio.setRetries(2, 5);
  radio.setPayloadSize(sizeof(MotionPacket));
  radio.openReadingPipe(1, RADIO_ADDRESS);
  radio.startListening();
}

void loop() {
  readRadio();
  printMotionFrame();
  printStatus();
}
