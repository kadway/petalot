// PETALOT motor test bench over Wi-Fi (NodeMCU / ESP8266 + A4988).
//
// Only the motor is needed: no heater, MOSFET, thermistor or strip switch.
// Open the page from a phone or PC and run the motor at a filament speed,
// change direction, or turn an exact number of revolutions.
//
// Wi-Fi: by default the board makes its own network
//   SSID "PETALOT-TEST", password "petalot123", page http://192.168.4.1
// To join your home network instead, fill in HOME_SSID / HOME_PASS below. If it
// cannot connect within 15 s it falls back to its own network. The address is
// printed on the serial monitor (115200 baud), and http://petalot-test.local
// works on most PCs and phones.
//
// Board: NodeMCU 1.0 (ESP-12E Module). No extra libraries.
// Pins are the PETALOT PCB 1405 ones, so the wiring stays valid for the full firmware.

#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <ESP8266mDNS.h>

// ---- Wi-Fi ------------------------------------------------------------------
const char *HOME_SSID = "";            // your router, or "" to always use the AP
const char *HOME_PASS = "";
const char *AP_SSID   = "PETALOT-TEST";
const char *AP_PASS   = "petalot123";  // 8+ characters

// ---- Pins (PCB 1405) ---------------------------------------------------------
#define PIN_EN     D1   // A4988 ENABLE, active LOW
#define PIN_STEP   D2   // GPIO4
#define PIN_DIR    D3   // GPIO0
#define PIN_HEATER D0   // held LOW here, in case a MOSFET is fitted later
const uint32_t STEP_MASK = 1UL << 4;   // GPIO4 = D2, for fast writes in the interrupt

// ---- Mechanics (same defaults as the firmware) ------------------------------
const float STEPS_PER_REV    = 200;    // 1.8 deg motor
const float MICROSTEPPING    = 16;     // MS1, MS2, MS3 all tied to VDD
const float GEAR_RATIO       = 46;     // motor revs per output rev
const float DRIVE_CM_PER_REV = 29;     // filament cm per output rev
const bool  DIR_FEED_LEVEL   = LOW;    // firmware feeds with DIR LOW
const float MAX_RPM          = 150;    // motor rpm ceiling for this test
const float ACCEL            = 6000;   // steps/s^2 ramp, avoids stalling at start
const float START_HZ         = 300;    // step rate the ramp starts from

const float USTEPS_PER_REV = STEPS_PER_REV * MICROSTEPPING;  // 3200

// ---- Step generator ------------------------------------------------------------
// Steps come from hardware timer1, so the web server cannot disturb them.
// (timer1 is also what analogWrite uses, so this sketch does not use analogWrite.)
volatile int32_t stepCount = 0;        // signed position in microsteps
volatile int32_t stepsLeft = -1;       // -1 = run continuously
volatile int8_t  stepSign = 1;
volatile bool    moving = false;

void IRAM_ATTR onStep() {
  uint32_t t0 = ESP.getCycleCount();
  GPOS = STEP_MASK;
  stepCount += stepSign;
  if (stepsLeft > 0 && --stepsLeft == 0) {
    timer1_disable();
    moving = false;
  }
  while (ESP.getCycleCount() - t0 < (F_CPU / 1000000UL) * 2) {}   // A4988 needs >= 1 us high
  GPOC = STEP_MASK;
}

float targetHz = 0;     // requested step rate
float currentHz = 0;    // ramped rate
bool  enabled = false;  // driver powered
bool  feedDir = true;
float speedCm = 25;     // last requested filament speed (cm/min)
unsigned long lastRamp = 0;

ESP8266WebServer server(80);

float cmToRpm(float cm) { return cm / DRIVE_CM_PER_REV * GEAR_RATIO; }
float rpmToHz(float rpm) { return rpm * USTEPS_PER_REV / 60.0f; }
float hzToRpm(float hz) { return hz * 60.0f / USTEPS_PER_REV; }

void applyRate(float hz) {
  uint32_t ticks = (uint32_t)(5000000.0f / hz);   // TIM_DIV16: 5 MHz
  if (ticks < 100) ticks = 100;
  timer1_write(ticks);
}

void startMotor(float rpm, int32_t steps) {
  if (rpm > MAX_RPM) rpm = MAX_RPM;
  if (rpm <= 0) return;
  noInterrupts();
  stepsLeft = steps;
  interrupts();
  digitalWrite(PIN_DIR, feedDir ? DIR_FEED_LEVEL : !DIR_FEED_LEVEL);
  stepSign = feedDir ? 1 : -1;
  digitalWrite(PIN_EN, LOW);
  enabled = true;
  delay(2);                            // driver wake-up
  targetHz = rpmToHz(rpm);
  if (!moving) {
    currentHz = min(START_HZ, targetHz);
    applyRate(currentHz);
    moving = true;
    timer1_enable(TIM_DIV16, TIM_EDGE, TIM_LOOP);
  }
  lastRamp = millis();
}

void stopMotor() {
  timer1_disable();
  moving = false;
  targetHz = currentHz = 0;
  digitalWrite(PIN_EN, HIGH);          // coils off: motor stays cool
  enabled = false;
}

void rampTask() {
  if (!moving) {
    if (enabled && stepsLeft == 0) {   // a move finished in the interrupt
      stopMotor();
    }
    return;
  }
  unsigned long now = millis();
  float dt = (now - lastRamp) / 1000.0f;
  if (dt < 0.01f) return;
  lastRamp = now;
  if (currentHz < targetHz) currentHz = min(targetHz, currentHz + ACCEL * dt);
  else if (currentHz > targetHz) currentHz = max(targetHz, currentHz - ACCEL * dt);
  applyRate(currentHz);
}

// ---- Web page ------------------------------------------------------------------
const char PAGE[] PROGMEM = R"HTML(<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PETALOT motor test</title>
<style>
body{font-family:system-ui,sans-serif;max-width:480px;margin:0 auto;padding:16px;background:#f4f4f2;color:#222}
h1{font-size:1.3em;margin:.2em 0 .8em}
.card{background:#fff;border-radius:10px;padding:14px;margin-bottom:12px;box-shadow:0 1px 3px #0002}
button{font-size:1em;padding:10px 14px;margin:4px 4px 4px 0;border:0;border-radius:8px;background:#2e7d32;color:#fff}
button.alt{background:#555}button.stop{background:#c62828;width:100%;font-size:1.2em}
input[type=range]{width:100%}
.row{display:flex;justify-content:space-between;margin:4px 0}
.big{font-size:1.6em;font-weight:600}
small{color:#666}
</style></head><body>
<h1>PETALOT motor test</h1>
<div class="card">
 <div class="row"><span>State</span><span id="st" class="big">-</span></div>
 <div class="row"><span>Motor</span><span id="rpm">-</span></div>
 <div class="row"><span>Filament</span><span id="cm">-</span></div>
 <div class="row"><span>Position</span><span id="pos">-</span></div>
 <div class="row"><span>Direction</span><span id="dir">-</span></div>
</div>
<div class="card">
 <div class="row"><span>Speed</span><span><b id="sv">25</b> cm/min (<span id="sr"></span> rpm)</span></div>
 <input id="sp" type="range" min="1" max="60" step="1" value="25">
 <small>Stock range is 5-35 cm/min. Above about 40 the motor may stall at 12 V.</small><br>
 <button onclick="go('/run?on=1&cm='+sp.value)">Run</button>
 <button class="alt" onclick="go('/dir?feed='+(feed?0:1))">Reverse</button>
</div>
<div class="card">
 <b>Exact turns of the motor shaft</b> (30 rpm)<br>
 <button class="alt" onclick="go('/turn?revs=1')">1 turn</button>
 <button class="alt" onclick="go('/turn?revs=10')">10 turns</button>
 <button class="alt" onclick="go('/turn?revs=46')">46 turns = 1 output turn</button><br>
 <small>Mark the shaft: 1 turn must end exactly where it started.</small>
</div>
<button class="stop" onclick="go('/stop')">STOP</button>
<p><small id="net"></small></p>
<script>
const G=46,C=29;let feed=1;
const sp=document.getElementById('sp');
function upd(){document.getElementById('sv').textContent=sp.value;
 document.getElementById('sr').textContent=(sp.value/C*G).toFixed(1);}
sp.oninput=upd;sp.onchange=()=>{if(window.running)go('/run?on=1&cm='+sp.value)};upd();
function go(u){fetch(u).then(poll)}
function poll(){fetch('/status').then(r=>r.json()).then(s=>{
 window.running=s.moving&&s.left<0;feed=s.feed;
 document.getElementById('st').textContent=s.moving?(s.left>0?'moving':'running'):'stopped';
 document.getElementById('st').style.color=s.moving?'#2e7d32':'#888';
 document.getElementById('rpm').textContent=s.rpm.toFixed(1)+' rpm';
 document.getElementById('cm').textContent=(s.rpm/G*C).toFixed(1)+' cm/min';
 document.getElementById('pos').textContent=(s.steps/3200).toFixed(2)+' motor turns';
 document.getElementById('dir').textContent=s.feed?'feed':'reverse';
 document.getElementById('net').textContent=s.net;}).catch(()=>{
 document.getElementById('st').textContent='no connection';})}
setInterval(poll,1000);poll();
</script></body></html>)HTML";

void sendOk() { server.send(200, "text/plain", "ok"); }

void setupRoutes() {
  server.on("/", []() { server.send_P(200, "text/html", PAGE); });
  server.on("/status", []() {
    char buf[220];
    String net = WiFi.getMode() == WIFI_AP
                   ? String("Own network ") + AP_SSID + ", " + WiFi.softAPIP().toString()
                   : String("Home Wi-Fi ") + WiFi.SSID() + ", " + WiFi.localIP().toString() +
                       ", " + WiFi.RSSI() + " dBm";
    snprintf(buf, sizeof(buf), "{\"moving\":%s,\"rpm\":%.2f,\"steps\":%ld,\"left\":%ld,\"feed\":%d,\"net\":\"%s\"}",
             moving ? "true" : "false", moving ? hzToRpm(currentHz) : 0.0f,
             (long)stepCount, (long)stepsLeft, feedDir ? 1 : 0, net.c_str());
    server.send(200, "application/json", buf);
  });
  server.on("/run", []() {
    if (server.arg("on") == "0") { stopMotor(); sendOk(); return; }
    if (server.hasArg("cm")) speedCm = server.arg("cm").toFloat();
    startMotor(cmToRpm(speedCm), -1);
    sendOk();
  });
  server.on("/dir", []() {
    bool wantFeed = server.arg("feed") != "0";
    if (wantFeed != feedDir) {
      bool wasRunning = moving && stepsLeft < 0;
      stopMotor();
      feedDir = wantFeed;
      if (wasRunning) startMotor(cmToRpm(speedCm), -1);
    }
    sendOk();
  });
  server.on("/turn", []() {
    float revs = server.arg("revs").toFloat();
    if (revs > 0) {
      stopMotor();
      startMotor(30, (int32_t)(revs * USTEPS_PER_REV + 0.5f));
    }
    sendOk();
  });
  server.on("/stop", []() { stopMotor(); sendOk(); });
  server.onNotFound([]() { server.send(404, "text/plain", "not found"); });
}

void setupWifi() {
  WiFi.persistent(false);
  if (strlen(HOME_SSID) > 0) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(HOME_SSID, HOME_PASS);
    Serial.printf("Joining %s", HOME_SSID);
    unsigned long t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) {
      delay(250);
      Serial.print('.');
    }
    Serial.println();
    if (WiFi.status() == WL_CONNECTED) {
      Serial.printf("Connected. Open http://%s\n", WiFi.localIP().toString().c_str());
      return;
    }
    Serial.println("Could not join, starting own network instead");
  }
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.printf("Own network \"%s\" (password %s). Open http://%s\n",
                AP_SSID, AP_PASS, WiFi.softAPIP().toString().c_str());
}

void setup() {
  // Safe state first: driver off, heater off.
  pinMode(PIN_HEATER, OUTPUT);
  digitalWrite(PIN_HEATER, LOW);
  pinMode(PIN_EN, OUTPUT);
  digitalWrite(PIN_EN, HIGH);
  pinMode(PIN_STEP, OUTPUT);
  digitalWrite(PIN_STEP, LOW);
  pinMode(PIN_DIR, OUTPUT);
  digitalWrite(PIN_DIR, DIR_FEED_LEVEL);

  Serial.begin(115200);
  delay(200);
  Serial.println("\nPETALOT motor Wi-Fi test");

  timer1_isr_init();
  timer1_attachInterrupt(onStep);
  timer1_disable();

  setupWifi();
  if (MDNS.begin("petalot-test")) MDNS.addService("http", "tcp", 80);
  setupRoutes();
  server.begin();
}

void loop() {
  server.handleClient();
  MDNS.update();
  rampTask();
}
