# NodeMCU bring-up (custom build)

A standalone test sketch for a PETALOT built on a **NodeMCU (ESP8266)** with a
**HW-389** base board instead of the PETALOT PCB. It checks the motor, the
strip sensor and the heater one at a time from the serial monitor, before you
flash the full firmware.

## Why the full firmware should work on this hardware

- The NodeMCU uses the same ESP8266 / ESP-12 module as the Wemos D1 mini, with
  the same `D0`–`D8` / `A0` pin names and the same 220k/100k divider on `A0`.
  The thermistor calibration table therefore still applies.
- The firmware already assumes a **1.8° motor** (`STEPS_PER_REVOLUTION = 200`
  in `Firmware/petalot/stepper.hpp`), so a 1.8° motor needs no change there.
  Only a 0.9° motor would need 400.
- The HW-389 only supplies power and breaks out the pins: it has no stepper
  driver and no heater MOSFET. You add those as modules (below), wired to the
  same pins as the DIY PCB v1.4.5 (`PCB 1405`).

## Power

The supply is **12 V**, as in the stock PETALOT, so the stock 12 V 40 W MK8
heater is the right one.

```
12 V PSU ─┬─ A4988 VMOT (motor), with a 100 µF capacitor (16 V or higher, 25 V preferred) at the pins
          ├─ heater, switched on its low side by the MOSFET
          └─ 12 V → 5 V buck regulator ── HW-389 5 V barrel jack ── NodeMCU
GND ── shared by the PSU, buck, HW-389, A4988 (both GND pins) and MOSFET source
```

- The HW-389 jack is treated as **5 V only**. Never put 12 V on it unless its
  listing says it accepts that.
- Set the buck output to 5 V with a multimeter **before** connecting the board.
  The same procedure as the stock DC-DC is in
  [before you switching on the electronics.md](../../before%20you%20switching%20on%20the%20electronics.md).
- Power budget: the 40 W heater draws about 3.3 A at 12 V and the motor about
  1 A, so the supply needs at least 5 A.
- USB and the 5 V jack can usually be connected together, because the NodeMCU
  has a diode on its USB 5 V. If your board heats up or misbehaves, unplug one of them.

## Wiring (same pins as PCB 1405)

| Function | NodeMCU pin | Connect to |
| --- | --- | --- |
| Driver enable | `D1` | A4988 `EN` (active LOW) |
| Step | `D2` | A4988 `STEP` |
| Direction | `D3` | A4988 `DIR` |
| Heater | `D0` | MOSFET gate through 100–220 Ω, plus 10k gate → GND |
| Thermistor | `A0` | `3V3` → NTC → `A0`, and a **2 kΩ** from `A0` → `GND` |
| Strip sensor | `D7` | limit switch between `3V3` and `D7`, plus **10 kΩ** `D7` → `GND` |

The thermistor resistor is **2 kΩ**, not the 10 kΩ drawn in
`Schematic/Schematic_petalot_2022-12-18.png`. That schematic predates firmware
1.4, and the BOM says "2K for R1 if firmware version >= 1.4". The firmware's
temperature table is calibrated for 2 kΩ.

Connectors to the outside: three 2-pin screw terminals (12 V power, heater,
strip switch), as in the BOM. The thermistor goes on a 2-pin header (or is
soldered directly), and the motor on a 4-pin header.

A4988 module:
- `VMOT`/`GND`: 12 V with a 100 µF capacitor close to the pins.
- `VDD`/`GND`: **5 V**, as in the stock schematic. On the custom build, a red
  A4988 clone fed from the NodeMCU `3V3` pin read 3.1 V on VDD, and its Vref
  stayed at 0 V. The motor only buzzed until VDD was moved to 5 V. Tie MS1–MS3
  to the same 5 V. The ESP's 3.3 V STEP/DIR/EN signals are below the 3.5 V
  HIGH threshold the datasheet gives at VDD = 5 V, but they work in practice,
  as on the stock PETALOT board.
- Vref is derived from VDD, so set it again after changing VDD.
- `RESET` tied to `SLEEP`.
- `MS1`, `MS2`, `MS3` tied to `VDD` for 1/16 microstepping. If they're left
  open, the driver runs full-step and the motor turns 16× faster than
  commanded. If you use another setting, change `MICROSTEPPING` in the sketch.
- Current: set Vref to about **0.4 V** (≈1 A) with the motor disconnected. See
  [before you switching on the electronics.md](../../before%20you%20switching%20on%20the%20electronics.md).
  Never plug or unplug the motor while the driver is powered.

Heater MOSFET: use a **logic-level** part such as the IRLZ44N from the BOM. The
common "IRF520 MOSFET module" does not turn on fully at 3.3 V and will run hot.

Boot pins: `D3` (GPIO0) and `D4` (GPIO2) must not be pulled LOW at power-up, and
`D8` (GPIO15) must not be pulled HIGH. The A4988 `DIR` input on `D3` is fine.
`D0` can go HIGH briefly at boot. The gate pull-down keeps that short and
harmless.

## Running the test

1. In the Arduino IDE, install the ESP8266 board package (see
   [INSTALL_LIBRARIES.md](../petalot/INSTALL_LIBRARIES.md), step 1). No
   libraries are needed for this sketch.
2. Select **Tools > Board > esp8266 > NodeMCU 1.0 (ESP-12E Module)** and open
   `nodemcu_bringup.ino`.
3. Upload, then open the serial monitor at **115200** baud with **Newline** line
   ending. A status line prints every second.

Suggested order:

| Step | Command | Pass when |
| --- | --- | --- |
| Strip sensor | (press the lever) | `strip sensor: PRESENT` / `absent` once per press, no chatter |
| Thermistor | `s` | at room temperature `T beta` is about 20–25 °C. `T table` is coarse below 30 °C |
| Motor steps | `turn 1` | shaft makes exactly one turn (mark it). Half a turn means 0.9° vs 1.8° or microstepping is wrong |
| Motor speed | `v 25` | smooth, quiet, about 40 rpm at the motor. `log off` makes it smoother |
| Direction | `dir` | flips the direction. Feed should pull the strip into the hotend |
| Heater | `h 100` then `h 210` | rises steadily and holds near the target. `h 0` turns it off |

`stop` turns the motor and heater off. The heater also switches off on an open
or shorted thermistor, above 250 °C, after 30 minutes, or if the temperature
stops rising while it is far below the target. `hmax <0-255>` limits the heater
duty for a first gentle test.

If `T table` and `T beta` disagree widely once the heater is hot, your
thermistor is not the stock type. Tell me its model (or its R25 and beta) and
I'll adjust the table.

## Next step: the full firmware

When everything passes, build `Firmware/petalot` with `#define PCB 1405` and
the board **NodeMCU 1.0 (ESP-12E Module)**. That gives you the web UI, Wi-Fi,
PID control, run-out logic and stats on the same wiring.
