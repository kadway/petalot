// PETALOT bring-up test for a NodeMCU (ESP8266) on a HW-389 base board.
//
// Tests the three subsystems one at a time over the serial monitor
// (115200 baud, line ending "Newline"): stepper motor, strip sensor (limit
// switch) and heater + thermistor. Wi-Fi is off and there are no libraries
// to install: only the ESP8266 board package.
//
// The pins match PETALOT PCB 1405 (DIY), so once everything passes here the
// full firmware (Firmware/petalot, PCB 1405) runs on the same wiring.
// See README.md in this folder for the wiring.

#include <ESP8266WiFi.h>

// ---------------------------------------------------------------------------
// Pins (identical to Firmware/petalot/pins.hpp, PCB 1405)
// ---------------------------------------------------------------------------
#define PIN_EN       D1   // A4988 ENABLE, active LOW
#define PIN_STEP     D2   // A4988 STEP
#define PIN_DIR      D3   // A4988 DIR (GPIO0: leave it free of pull-downs, boot pin)
#define PIN_THERM    A0   // 3V3 -> NTC -> A0 -> 2k -> GND
#define PIN_HEATER   D0   // MOSFET gate
#define PIN_FILAMENT D7   // HIGH = strip present (switch to 3V3, 10k pull-down)

// ---------------------------------------------------------------------------
// Motor. The stock firmware already assumes a 1.8 deg motor (200 steps/rev,
// see Firmware/petalot/stepper.hpp). Use 400 here for a 0.9 deg motor.
// ---------------------------------------------------------------------------
const float MOTOR_STEPS_PER_REV = 200;   // 1.8 deg/step
const float MICROSTEPPING       = 16;    // must match MS1/MS2/MS3 on the driver
const float GEAR_RATIO          = 46;    // motor revs per output rev (stock 46, new gearbox 50)
const float DRIVE_CM_PER_REV    = 29;    // filament cm per output rev (stock pulley)
const float MAX_MOTOR_RPM       = 150;   // ceiling for this test
const bool  DIR_FEED_LEVEL      = LOW;   // stock firmware feeds with DIR LOW

// ---------------------------------------------------------------------------
// Heater safety
// ---------------------------------------------------------------------------
const float HARD_MAX_T          = 250;   // heater forced off above this
const float MAX_TARGET_T        = 240;   // highest target accepted
const float HYSTERESIS_T        = 2;     // bang-bang band below the target
const unsigned long WATCH_MS    = 60000; // must gain WATCH_RISE_T in this window...
const float WATCH_RISE_T        = 5;     // ...while more than 20 C below target
const unsigned long HEAT_MAX_MS = 30UL * 60 * 1000; // auto-off after 30 min
const int AR_MIN = 4, AR_MAX = 1021;     // outside = open / shorted thermistor

// Calibration table from Firmware/petalot/hotend.hpp (ADC -> C), for the
// stock MK8 thermistor with a 2k bottom resistor.
const int temptable[][2] = {
  { 960, 250 }, { 922, 230 }, { 833, 200 }, { 703, 170 },
  { 454, 130 }, { 157, 80 },  { 31, 30 },   { 17, 10 }
};
const int TEMP_ROWS = sizeof(temptable) / sizeof(temptable[0]);

// Beta-model estimate, printed next to the table value so you can tell
// whether your heater's thermistor behaves like the stock one.
const float NTC_R25  = 100000;  // ohms at 25 C
const float NTC_BETA = 3950;
const float R_BOTTOM = 2000;    // the 2k resistor A0 -> GND
const float BOARD_DIV_R = 320000; // NodeMCU/D1 mini A0 divider (220k + 100k)
const float ADC_FULL_SCALE_V = 3.2; // pin voltage that reads 1023 through that divider

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
bool motorOn = false;
bool dirFeed = true;
float motorRpm = 0;
unsigned long stepIntervalUs = 0, lastStepUs = 0;
long stepsLeft = -1;            // -1 = run continuously

bool heaterOn = false;
float targetT = 0;
int heaterMaxPwm = 255;
int heaterPwm = 0;
unsigned long heatStartMs = 0, watchMs = 0;
float watchRefT = 0;

int lastAR = 0;
float tableT = NAN, betaT = NAN;
unsigned long lastSampleMs = 0, lastLogMs = 0;
bool logOn = true;

bool filament = false, filamentRaw = false;
unsigned long filamentChangeMs = 0;
unsigned long filamentCount = 0;

String line;

// ---------------------------------------------------------------------------
// Temperature
// ---------------------------------------------------------------------------
float tableTemp(int ar) {
  int i;
  for (i = 0; i < TEMP_ROWS; i++) if (ar >= temptable[i][0]) break;
  if (i == 0) return temptable[0][1];
  int hi = (i == TEMP_ROWS) ? TEMP_ROWS - 1 : i;
  int lo = hi - 1;
  return temptable[lo][1] + (float)(ar - temptable[lo][0]) *
         (temptable[hi][1] - temptable[lo][1]) / (temptable[hi][0] - temptable[lo][0]);
}

float betaTemp(int ar) {
  float vpin = ar / 1023.0f * ADC_FULL_SCALE_V;
  if (vpin <= 0.001f || vpin >= 3.299f) return NAN;
  float rb = 1.0f / (1.0f / R_BOTTOM + 1.0f / BOARD_DIV_R);
  float rntc = rb * (3.3f - vpin) / vpin;
  return 1.0f / (1.0f / 298.15f + log(rntc / NTC_R25) / NTC_BETA) - 273.15f;
}

// ---------------------------------------------------------------------------
// Motor
// ---------------------------------------------------------------------------
float stepsPerMotorRev() { return MOTOR_STEPS_PER_REV * MICROSTEPPING; }

void motorStop() {
  motorOn = false;
  stepsLeft = -1;
  digitalWrite(PIN_EN, HIGH);
}

void motorRun(float rpm, long steps) {
  if (rpm <= 0) { motorStop(); Serial.println("motor: off"); return; }
  if (rpm > MAX_MOTOR_RPM) rpm = MAX_MOTOR_RPM;
  motorRpm = rpm;
  stepIntervalUs = (unsigned long)(60e6 / (rpm * stepsPerMotorRev()));
  stepsLeft = steps;
  digitalWrite(PIN_DIR, dirFeed ? DIR_FEED_LEVEL : !DIR_FEED_LEVEL);
  digitalWrite(PIN_EN, LOW);
  lastStepUs = micros();
  motorOn = true;
  Serial.printf("motor: %.1f rpm (%.0f steps/s, %.1f cm/min filament), %s%s\n",
                rpm, rpm * stepsPerMotorRev() / 60.0f,
                rpm / GEAR_RATIO * DRIVE_CM_PER_REV,
                dirFeed ? "feed" : "reverse",
                steps > 0 ? String(", " + String(steps) + " steps").c_str() : "");
}

void motorTask() {
  if (!motorOn) return;
  unsigned long now = micros();
  if (now - lastStepUs < stepIntervalUs) return;
  lastStepUs += stepIntervalUs;
  if (now - lastStepUs > stepIntervalUs) lastStepUs = now; // fell behind: no burst
  digitalWrite(PIN_STEP, HIGH);
  delayMicroseconds(2);           // A4988 needs >= 1 us
  digitalWrite(PIN_STEP, LOW);
  if (stepsLeft > 0 && --stepsLeft == 0) {
    motorStop();
    Serial.println("motor: move done");
  }
}

// ---------------------------------------------------------------------------
// Heater
// ---------------------------------------------------------------------------
void heaterOff(const char *why) {
  heaterOn = false;
  heaterPwm = 0;
  analogWrite(PIN_HEATER, 0);
  Serial.printf("heater: OFF (%s)\n", why);
}

void heaterTask() {
  if (millis() - lastSampleMs < 250) return;
  lastSampleMs = millis();

  int ar = analogRead(PIN_THERM);
  int avg = (ar + lastAR) / 2;
  lastAR = ar;
  bool valid = avg > AR_MIN && avg < AR_MAX;
  tableT = valid ? tableTemp(avg) : NAN;
  betaT = valid ? betaTemp(avg) : NAN;

  if (!heaterOn) return;

  if (!valid) { heaterOff("thermistor open or shorted"); return; }
  if (tableT >= HARD_MAX_T) { heaterOff("over temperature"); return; }
  if (millis() - heatStartMs > HEAT_MAX_MS) { heaterOff("30 min limit"); return; }

  // Watchdog: far below target, the temperature must keep rising.
  if (tableT >= watchRefT + WATCH_RISE_T || tableT > targetT - 20) {
    watchRefT = tableT;
    watchMs = millis();
  } else if (millis() - watchMs > WATCH_MS) {
    heaterOff("no temperature rise: check heater, MOSFET and thermistor placement");
    return;
  }

  // Bang-bang with a small band: full (capped) power below, off above.
  if (tableT < targetT - HYSTERESIS_T) heaterPwm = heaterMaxPwm;
  else if (tableT >= targetT) heaterPwm = 0;
  analogWrite(PIN_HEATER, heaterPwm);
}

// ---------------------------------------------------------------------------
// Strip sensor
// ---------------------------------------------------------------------------
void filamentTask() {
  bool raw = digitalRead(PIN_FILAMENT);
  if (raw != filamentRaw) { filamentRaw = raw; filamentChangeMs = millis(); }
  if (raw != filament && millis() - filamentChangeMs > 30) {   // 30 ms debounce
    filament = raw;
    filamentCount++;
    Serial.printf("strip sensor: %s (change #%lu)\n", filament ? "PRESENT" : "absent", filamentCount);
  }
}

// ---------------------------------------------------------------------------
// Serial commands
// ---------------------------------------------------------------------------
void printStatus() {
  Serial.printf("ADC %4d | T table %s | T beta %s | strip %s | heater %s %3d/255 | motor %s\n",
                lastAR,
                isnan(tableT) ? " fault" : String(tableT, 1).c_str(),
                isnan(betaT) ? " fault" : String(betaT, 1).c_str(),
                filament ? "PRESENT" : "absent",
                heaterOn ? String("-> " + String(targetT, 0) + "C").c_str() : "off",
                heaterPwm,
                motorOn ? String(String(motorRpm, 1) + " rpm").c_str() : "off");
}

void printHelp() {
  Serial.println();
  Serial.println("PETALOT NodeMCU bring-up. Commands:");
  Serial.println("  m <rpm>     run the motor at <rpm> motor revolutions per minute (m 0 = stop)");
  Serial.println("  v <cm/min>  run at a filament speed (uses GEAR_RATIO and DRIVE_CM_PER_REV)");
  Serial.println("  turn [n]    turn the motor shaft exactly n revolutions at 30 rpm (default 1)");
  Serial.println("  dir         toggle feed / reverse");
  Serial.println("  h <C>       heat to <C> (h 0 = off)");
  Serial.println("  hmax <pwm>  cap the heater duty, 0-255 (default 255)");
  Serial.println("  s           print status once");
  Serial.println("  log on|off  status every second");
  Serial.println("  stop        motor and heater off");
  Serial.printf("Config: %.0f steps/rev x %.0f microsteps, gear %.0f:1, %.0f cm per output rev\n",
                MOTOR_STEPS_PER_REV, MICROSTEPPING, GEAR_RATIO, DRIVE_CM_PER_REV);
  Serial.println();
}

void handleCommand(String cmd) {
  cmd.trim();
  cmd.toLowerCase();
  if (cmd.length() == 0) return;
  int sp = cmd.indexOf(' ');
  String name = sp < 0 ? cmd : cmd.substring(0, sp);
  String arg = sp < 0 ? "" : cmd.substring(sp + 1);
  arg.trim();

  if (name == "m") {
    motorRun(arg.toFloat(), -1);
  } else if (name == "v") {
    float cm = arg.toFloat();
    motorRun(cm / DRIVE_CM_PER_REV * GEAR_RATIO, -1);
  } else if (name == "turn") {
    float n = arg.length() ? arg.toFloat() : 1;
    if (n > 0) motorRun(30, (long)(n * stepsPerMotorRev() + 0.5f));
  } else if (name == "dir") {
    dirFeed = !dirFeed;
    if (motorOn) digitalWrite(PIN_DIR, dirFeed ? DIR_FEED_LEVEL : !DIR_FEED_LEVEL);
    Serial.printf("direction: %s\n", dirFeed ? "feed" : "reverse");
  } else if (name == "h") {
    float t = arg.toFloat();
    if (t <= 0) { heaterOff("user"); return; }
    if (t > MAX_TARGET_T) t = MAX_TARGET_T;
    if (isnan(tableT)) { Serial.println("heater: refused, thermistor reads open/shorted"); return; }
    targetT = t;
    if (!heaterOn) {
      heatStartMs = watchMs = millis();
      watchRefT = tableT;
    }
    heaterOn = true;
    Serial.printf("heater: target %.0f C, max duty %d/255\n", targetT, heaterMaxPwm);
  } else if (name == "hmax") {
    heaterMaxPwm = constrain(arg.toInt(), 0, 255);
    Serial.printf("heater: max duty %d/255\n", heaterMaxPwm);
  } else if (name == "s") {
    printStatus();
  } else if (name == "log") {
    logOn = (arg != "off");
    Serial.printf("log: %s\n", logOn ? "on" : "off");
  } else if (name == "stop") {
    motorStop();
    heaterOff("user");
    Serial.println("motor: off");
  } else {
    printHelp();
  }
}

void serialTask() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (line.length()) handleCommand(line);
      line = "";
    } else if (line.length() < 40) {
      line += c;
    }
  }
}

// ---------------------------------------------------------------------------
void setup() {
  // Outputs to a safe state before anything else.
  pinMode(PIN_HEATER, OUTPUT);
  digitalWrite(PIN_HEATER, LOW);
  pinMode(PIN_EN, OUTPUT);
  digitalWrite(PIN_EN, HIGH);          // driver disabled
  pinMode(PIN_STEP, OUTPUT);
  digitalWrite(PIN_STEP, LOW);
  pinMode(PIN_DIR, OUTPUT);
  digitalWrite(PIN_DIR, DIR_FEED_LEVEL);
  pinMode(PIN_FILAMENT, INPUT);        // external 10k pull-down

  analogWriteRange(255);               // same 0-255 scale as the firmware
  analogWriteFreq(1000);
  analogWrite(PIN_HEATER, 0);

  WiFi.mode(WIFI_OFF);
  WiFi.forceSleepBegin();

  Serial.begin(115200);
  delay(200);
  lastAR = analogRead(PIN_THERM);
  filament = filamentRaw = digitalRead(PIN_FILAMENT);
  printHelp();
}

void loop() {
  motorTask();
  filamentTask();
  heaterTask();
  serialTask();
  if (logOn && millis() - lastLogMs >= 1000) {
    lastLogMs = millis();
    printStatus();
  }
}
