/*
 * Arduino Uno control node
 * ------------------------
 * Drives the 4-wheel differential platform (L298N), avoids obstacles
 * with an HC-SR04, and runs the spray sequence (MG996R servo + relay pump)
 * when the ESP32-CAM sends sprayFlag = 1.
 *
 * Spray sequence: stop -> aim nozzle -> pump on 1 s -> nozzle back -> resume.
 * A 3 s cooldown prevents repeat sprays on the same plant.
 *
 * Wiring: ENA 5, IN1 4, IN2 7, IN3 8, IN4 12, ENB 6, servo 9, relay 2,
 *         HC-SR04 trig A0 / echo A1, camera link RX on D10 (SoftwareSerial).
 */
#include <SoftwareSerial.h>
#include <Servo.h>

SoftwareSerial camLink(10, 11);   // RX=10 (from CAM GPIO13), TX=11 unused. 9600.

const int ENA = 5;   // LEFT speed (PWM)
const int IN1 = 4;
const int IN2 = 7;
const int IN3 = 8;   // RIGHT direction
const int IN4 = 12;
const int ENB = 6;   // RIGHT speed (PWM)

const int SERVO_PIN = 9;
const int RELAY_PIN = 2;
const bool RELAY_ON = HIGH;       // set LOW if relay is active-LOW

const int TRIG_PIN = A0;
const int ECHO_PIN = A1;

Servo nozzle;

const int DRIVE_SPEED  = 150;
const int TURN_SPEED   = 150;
const int OBSTACLE_CM  = 20;
const int NOZZLE_FORWARD = 90;
const int NOZZLE_RIGHT   = 0;
const unsigned long SPRAY_MS = 1000;

const unsigned long SPRAY_COOLDOWN = 3000;
unsigned long lastSprayTime = 0;

char buf[40];
int  bufIdx = 0;

// ---- direction logic flipped so true = FORWARD ----
void setLeft(int spd, bool fwd)  { digitalWrite(IN1, !fwd); digitalWrite(IN2, fwd); analogWrite(ENA, spd); }
void setRight(int spd, bool fwd) { digitalWrite(IN3, !fwd); digitalWrite(IN4, fwd); analogWrite(ENB, spd); }

void driveForward() { setLeft(DRIVE_SPEED, true);  setRight(DRIVE_SPEED, true); }
void stopMotors()   { analogWrite(ENA, 0); analogWrite(ENB, 0); }
void reverse()      { setLeft(DRIVE_SPEED, false); setRight(DRIVE_SPEED, false); }
void turnRight()    { setLeft(TURN_SPEED, true);   setRight(TURN_SPEED, false); }

long readDistanceCm() {
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long dur = pulseIn(ECHO_PIN, HIGH, 30000UL);
  if (dur == 0) return 999;          // no echo = path clear
  long cm = dur * 0.034 / 2;
  if (cm < 2) return 999;            // below sensor min range = ignore noise
  return cm;
}

void avoidObstacle() {
  stopMotors();  delay(150);
  reverse();     delay(400);
  stopMotors();  delay(100);
  turnRight();   delay(500);
  stopMotors();  delay(100);
}

void doSpray() {
  stopMotors();
  nozzle.write(NOZZLE_RIGHT);
  delay(400);
  digitalWrite(RELAY_PIN, RELAY_ON);
  delay(SPRAY_MS);
  digitalWrite(RELAY_PIN, !RELAY_ON);
  nozzle.write(NOZZLE_FORWARD);
  delay(400);
}

void handleLine(char* line) {
  char* p = strtok(line, ",");
  if (!p) return;
  int cls = atoi(p);
  p = strtok(NULL, ",");
  float conf = p ? atof(p) : 0.0f;
  p = strtok(NULL, ",");
  int spray = p ? atoi(p) : 0;

  Serial.print("class="); Serial.print(cls);
  Serial.print(" conf="); Serial.print(conf);
  Serial.print(" spray="); Serial.println(spray);

  if (spray == 1 && millis() - lastSprayTime > SPRAY_COOLDOWN) {
    doSpray();
    lastSprayTime = millis();
    while (camLink.available()) camLink.read();
    bufIdx = 0;
  }
}

void setup() {
  Serial.begin(9600);
  camLink.begin(9600);

  int outs[] = {ENA, IN1, IN2, IN3, IN4, ENB, RELAY_PIN, TRIG_PIN};
  for (int i = 0; i < 8; i++) pinMode(outs[i], OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  digitalWrite(RELAY_PIN, !RELAY_ON);
  nozzle.attach(SERVO_PIN);
  nozzle.write(NOZZLE_FORWARD);

  Serial.println("Controller ready.");
}

void loop() {
  // obstacle check with a confirming second read
  long dist = readDistanceCm();
  if (dist < OBSTACLE_CM) {
    delay(30);
    if (readDistanceCm() < OBSTACLE_CM) {   // confirm before avoiding
      avoidObstacle();
    }
  } else {
    driveForward();
  }

  while (camLink.available()) {
    char c = camLink.read();
    if (c == '\n') {
      buf[bufIdx] = '\0';
      handleLine(buf);
      bufIdx = 0;
    } else if (c != '\r' && bufIdx < 39) {
      buf[bufIdx++] = c;
    }
  }
}