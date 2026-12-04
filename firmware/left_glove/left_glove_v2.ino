#include <Wire.h>
#include <SPI.h>
#include <RF24.h>
#include <math.h>

// Vocal Gloves V2 - LEFT TRANSMITTER
// Arduino Nano + MPU6050 + nRF24L01
// Existing wiring: MPU SDA=A4, SCL=A5; button=D4; LED=D3;
// nRF24 CE=D9, CSN=D10, MOSI=D11, MISO=D12, SCK=D13.

#define MPU_ADDR 0x68
#define BUTTON_PIN 4
#define LED_PIN 3

RF24 radio(9, 10);
const byte RADIO_ADDRESS[6] = "VOC01";

const byte PACKET_MOTION = 1;
const byte PACKET_MASTER = 2;
const byte HAND_LEFT = 1;

struct __attribute__((packed)) MotionPacket {
  byte type;
  byte handID;
  byte sequence;
  int16_t pitchCentiDeg;
  int16_t rollCentiDeg;
};

MotionPacket packet;
byte sequenceNumber = 0;

bool masterEnabled = true;
bool lastButtonReading = HIGH;
bool stableButtonState = HIGH;
unsigned long lastDebounceTime = 0;

float gyroXOffset = 0;
float gyroYOffset = 0;
float pitchAngle = 0;
float rollAngle = 0;
unsigned long lastSampleUs = 0;
unsigned long lastTransmitMs = 0;
unsigned long lastMasterSendMs = 0;

const unsigned long SAMPLE_INTERVAL_MS = 10; // 100 Hz sensor update
const unsigned long TRANSMIT_INTERVAL_MS = 20; // 50 Hz radio update
const unsigned long LEFT_SLOT_OFFSET_MS = 0;

bool writeMPU(byte reg, byte value) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool readMPU(int16_t &ax, int16_t &ay, int16_t &az,
             int16_t &gx, int16_t &gy, int16_t &gz) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU_ADDR, (uint8_t)14, (uint8_t)true) != 14) return false;

  ax = (int16_t)((Wire.read() << 8) | Wire.read());
  ay = (int16_t)((Wire.read() << 8) | Wire.read());
  az = (int16_t)((Wire.read() << 8) | Wire.read());
  Wire.read(); Wire.read(); // temperature
  gx = (int16_t)((Wire.read() << 8) | Wire.read());
  gy = (int16_t)((Wire.read() << 8) | Wire.read());
  gz = (int16_t)((Wire.read() << 8) | Wire.read());
  return true;
}

bool initializeMPU() {
  if (!writeMPU(0x6B, 0x00)) return false; // wake
  delay(100);
  writeMPU(0x1C, 0x00); // +/-2g
  writeMPU(0x1B, 0x00); // +/-250 deg/s
  writeMPU(0x1A, 0x03); // DLPF
  writeMPU(0x19, 0x04); // about 200 Hz internal sample rate
  delay(100);
  int16_t ax, ay, az, gx, gy, gz;
  return readMPU(ax, ay, az, gx, gy, gz);
}

bool calibrateMPU() {
  Serial.println(F("LEFT: Keep glove still in neutral driving position."));
  delay(1500);

  const int samples = 300;
  float sumGX = 0, sumGY = 0, sumPitch = 0, sumRoll = 0;
  int valid = 0;

  for (int i = 0; i < samples; i++) {
    int16_t ax, ay, az, gx, gy, gz;
    if (readMPU(ax, ay, az, gx, gy, gz)) {
      float x = ax / 16384.0f, y = ay / 16384.0f, z = az / 16384.0f;
      sumPitch += atan2(x, sqrt(y * y + z * z)) * 180.0f / PI;
      sumRoll += atan2(y, z) * 180.0f / PI;
      sumGX += gx / 131.0f;
      sumGY += gy / 131.0f;
      valid++;
    }
    delay(4);
  }

  if (valid < 250) return false;
  gyroXOffset = sumGX / valid;
  gyroYOffset = sumGY / valid;
  pitchAngle = sumPitch / valid;
  rollAngle = sumRoll / valid;
  return true;
}

bool updateOrientation() {
  int16_t axRaw, ayRaw, azRaw, gxRaw, gyRaw, gzRaw;
  if (!readMPU(axRaw, ayRaw, azRaw, gxRaw, gyRaw, gzRaw)) return false;

  unsigned long nowUs = micros();
  float dt = (nowUs - lastSampleUs) / 1000000.0f;
  lastSampleUs = nowUs;
  if (dt <= 0 || dt > 0.08f) return false;

  float ax = axRaw / 16384.0f, ay = ayRaw / 16384.0f, az = azRaw / 16384.0f;
  float accelPitch = atan2(ax, sqrt(ay * ay + az * az)) * 180.0f / PI;
  float accelRoll = atan2(ay, az) * 180.0f / PI;
  float rateX = gxRaw / 131.0f - gyroXOffset;
  float rateY = gyRaw / 131.0f - gyroYOffset;

  // Complementary filter: gyro gives responsive motion; accelerometer corrects drift.
  pitchAngle = 0.96f * (pitchAngle + rateY * dt) + 0.04f * accelPitch;
  rollAngle  = 0.96f * (rollAngle  + rateX * dt) + 0.04f * accelRoll;
  return true;
}

void sendMasterState() {
  MotionPacket state;
  state.type = PACKET_MASTER;
  state.handID = HAND_LEFT;
  state.sequence = ++sequenceNumber;
  state.pitchCentiDeg = masterEnabled ? 1 : 0;
  state.rollCentiDeg = 0;
  radio.write(&state, sizeof(state));
  lastMasterSendMs = millis();
}

void checkButton() {
  bool reading = digitalRead(BUTTON_PIN);
  if (reading != lastButtonReading) lastDebounceTime = millis();

  if (millis() - lastDebounceTime > 35) {
    if (reading != stableButtonState) {
      stableButtonState = reading;
      if (stableButtonState == LOW) {
        masterEnabled = !masterEnabled;
        digitalWrite(LED_PIN, masterEnabled ? HIGH : LOW);
        sendMasterState();
        Serial.println(masterEnabled ? F("GAME MODE ENABLED") : F("GAME MODE DISABLED"));
      }
    }
  }
  lastButtonReading = reading;
}

void sendMotion() {
  packet.type = PACKET_MOTION;
  packet.handID = HAND_LEFT;
  packet.sequence = ++sequenceNumber;
  packet.pitchCentiDeg = (int16_t)constrain((int)(pitchAngle * 100.0f), -18000, 18000);
  packet.rollCentiDeg = (int16_t)constrain((int)(rollAngle * 100.0f), -18000, 18000);
  radio.write(&packet, sizeof(packet));
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, HIGH);

  Wire.begin();
  Wire.setClock(400000);

  if (!initializeMPU()) {
    Serial.println(F("ERROR: LEFT MPU6050 not detected. Check I2C wiring."));
    while (true) delay(500);
  }
  if (!calibrateMPU()) {
    Serial.println(F("ERROR: LEFT MPU6050 calibration failed."));
    while (true) delay(500);
  }

  if (!radio.begin()) {
    Serial.println(F("ERROR: LEFT nRF24L01 not detected."));
    while (true) delay(500);
  }
  radio.setChannel(100);
  radio.setDataRate(RF24_250KBPS);
  radio.setPALevel(RF24_PA_LOW);
  radio.setAutoAck(true);
  radio.setRetries(2, 5);
  radio.setPayloadSize(sizeof(MotionPacket));
  radio.openWritingPipe(RADIO_ADDRESS);
  radio.stopListening();

  lastSampleUs = micros();
  lastTransmitMs = millis();
  sendMasterState();
  Serial.println(F("LEFT V2 READY - 50 Hz telemetry"));
}

void loop() {
  checkButton();
  unsigned long now = millis();

  if (now - lastSampleUs / 1000UL >= SAMPLE_INTERVAL_MS) {
    updateOrientation();
  }

  // Repeat master status occasionally so receiver can recover after startup.
  if (now - lastMasterSendMs >= 1000) sendMasterState();

  if (masterEnabled && now - lastTransmitMs >= TRANSMIT_INTERVAL_MS) {
    lastTransmitMs = now;
    sendMotion();
  }
}
