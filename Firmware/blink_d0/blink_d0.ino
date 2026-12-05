// Blink test for the NodeMCU (ESP8266): blinks an LED on D0 and the onboard LED.
//
// Wiring: D0 -> 220-330 ohm resistor -> LED anode (long leg), LED cathode -> GND.
// Board:  NodeMCU 1.0 (ESP-12E Module). Serial monitor: 115200 baud.
//
// Send a number (e.g. 200) over serial to change the blink interval in ms.

const int LED_EXT = D0;            // GPIO16, your external LED (HIGH = on)
const int LED_ONBOARD = LED_BUILTIN; // GPIO2 / D4, blue LED on the ESP module (LOW = on)

unsigned long intervalMs = 500;
unsigned long lastToggle = 0;
unsigned long blinks = 0;
bool ledOn = false;

void setup() {
  pinMode(LED_EXT, OUTPUT);
  pinMode(LED_ONBOARD, OUTPUT);
  digitalWrite(LED_EXT, LOW);
  digitalWrite(LED_ONBOARD, HIGH);

  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.println("NodeMCU blink test on D0");
  Serial.printf("Chip ID %06X, flash %u KB, CPU %u MHz\n",
                ESP.getChipId(), ESP.getFlashChipRealSize() / 1024, ESP.getCpuFreqMHz());
  Serial.println("Send a number to set the interval in ms (20-5000).");
}

void loop() {
  if (millis() - lastToggle >= intervalMs) {
    lastToggle = millis();
    ledOn = !ledOn;
    digitalWrite(LED_EXT, ledOn ? HIGH : LOW);
    digitalWrite(LED_ONBOARD, ledOn ? LOW : HIGH);
    if (ledOn) Serial.printf("blink %lu\n", ++blinks);
  }

  if (Serial.available()) {
    long ms = Serial.parseInt();
    while (Serial.available()) Serial.read();   // drop the line ending
    if (ms >= 20 && ms <= 5000) {
      intervalMs = ms;
      Serial.printf("interval set to %lu ms\n", intervalMs);
    }
  }
}
