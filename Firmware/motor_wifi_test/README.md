# Motor test bench over Wi-Fi

Runs the stepper from a web page on your phone or PC. Only the NodeMCU, the
A4988, the motor and the 12 V supply are needed: no heater, MOSFET, thermistor
or strip switch.

## Wiring for this test

```
12 V PSU + ──────────────┬── A4988 VMOT
                         ├── 100 µF capacitor + (16 V or higher, 25 V preferred), right at VMOT/GND
                         └── buck IN+ → 5 V OUT ── HW-389 5 V jack (NodeMCU)
12 V PSU − ── A4988 GND (both pins), capacitor −, buck GND, HW-389 GND

NodeMCU D1 ── A4988 EN     (+ 10 kΩ EN → 3V3 keeps the driver off while the ESP boots)
NodeMCU D2 ── A4988 STEP
NodeMCU D3 ── A4988 DIR
5 V (buck) ── A4988 VDD, MS1, MS2, MS3     (1/16 microstepping; 3V3 was too weak on a clone board)
A4988 RESET ─ A4988 SLEEP  (jumper)
A4988 1A/1B ─ one motor coil, 2A/2B ─ the other coil
```

- **Coil pairs:** with a multimeter, the two wires of one coil read a few ohms
  between them (17HS4401: about 1.5–2 Ω). Wires from different coils read open.
- **Current (Vref):** set it before connecting the motor. On the Pololu-style
  board with `R050` sense resistors, 0.4 V gives about 1 A (Vref × 2.5). Many
  red clone boards have `R100` resistors, where the same 1 A needs **0.8 V**
  (Vref × 1.25). Read the marking on the two small resistors near the chip.
- **Never plug or unplug the motor with power on.**

## Running it

1. Open `motor_wifi_test.ino` in VS Code or the Arduino IDE, board
   **NodeMCU 1.0 (ESP-12E Module)**, and upload it over USB.
2. Optional: put your router's name and password in `HOME_SSID` / `HOME_PASS`
   first. Otherwise the board makes its own network.
3. On your phone, join **PETALOT-TEST** (password `petalot123`) and open
   **http://192.168.4.1**. On home Wi-Fi, use the address printed on the serial
   monitor, or http://petalot-test.local.

| Check | How | Pass when |
| --- | --- | --- |
| Steps per turn | **1 turn** with a mark on the shaft | the mark comes back exactly to its start. 16 fast turns means MS1–MS3 are not connected (full-step mode) |
| Smooth running | **Run** at 25 cm/min (about 40 rpm) | quiet and even. Grinding or jitter means a coil pair is swapped or the current is too low |
| Direction | **Reverse** | turns the other way. "Feed" should pull the strip into the hotend |
| Speed range | slider from 5 to 35 cm/min | runs everywhere without stalling |
| Temperature | run 10 minutes | driver heatsink and motor warm, not too hot to touch |

**STOP** switches the driver off completely, so the motor can be turned by hand.

Steps come from a hardware timer, so Wi-Fi traffic does not make the motor
stutter. Speeds use the stock gearbox (46:1) and pulley (29 cm per output turn).
