# PETALOT

Machine that turns PET bottles into 3D-printer filament. This repo holds the
ESP8266 firmware (with its embedded web UI), the Android companion app, the
PCB files, and the BOM / parts lists.

## Repository map

| Path | What it is |
| --- | --- |
| `Firmware/petalot/` | Arduino sketch. `petalot.ino` (entry, `PCB` and `VERSION` defines), `pins.hpp` (pin map per PCB), `conf.hpp` (defaults, gearbox), `hotend.hpp`, `stepper.hpp`, `display.hpp`, `wifi.hpp`, `server.hpp`, `ota.hpp` |
| `Firmware/petalot/web_ui.h` | The whole web UI as one C raw string (HTML/CSS/JS, 12 languages) |
| `Firmware/petalot/web_ui_gz.h` | Generated gzip of `web_ui.h`. Never edit by hand |
| `Firmware/petalot/build/esp8266.esp8266.d1_mini_clone/` | Published `.bin` files and `latest.json` (read by online update) |
| `Firmware/motor_wifi_test/` | Wi-Fi web page to run the stepper alone (A4988 on PCB 1405 pins, steps from timer1). Not part of releases |
| `Firmware/blink_d0/` | Minimal NodeMCU blink + serial test (LED on D0). Not part of releases |
| `Firmware/nodemcu_bringup/` | Standalone serial test sketch (motor, strip sensor, heater) for the custom NodeMCU + HW-389 build, wired as PCB 1405. Not part of releases |
| `Firmware/tools/` | `release.sh`, `check_web_ui.py`, `gen_web_gzip.py`, `gen_latest_json.py`, `webui_preview.py` (see its README) |
| `App/android/` | Kotlin Android app (`com.function3d.petalot`), 12 locales under `res/values-*` |
| `App/dist/` | Published `petalot.apk` and `app-latest.json` (read by in-app update) |
| `hardware/` | Photos of the custom build's parts. `hardware/tools/3mf_to_stl.py` converts Bambu/Orca 3MF files into one STL per part. `hardware/psu_box/` holds the generated S-120-24 PSU cover (`psu_box.py` generates the STLs and renders). `hardware/strip_sensor_20mm/` is the strip sensor reworked for a 20 mm (KW11) micro switch, generated from the stock STL by `strip_sensor_20mm.py`. `hardware/heater_driver/` is a two-NPN 12 V gate driver for a non-logic-level heater MOSFET (`heater_driver.py` draws the schematic). `hardware/spool_cc2/` re-bores the 90 % spool core to 53 mm for the CC2 spool holder and fills the flanges with rings of strand-anchor holes (`spool_cc2.py`; `--od 200` makes the Elegoo-size version that fits the Sovol SH01 dryer, `--width 60` widens it to the Elegoo spool width). `hardware/spool_1kg/` is a 1 kg spool at Elegoo size (Ø200, Ø100 drum, 43 mm wide, hex flanges, 2 parts + 3 M3 × 30) for the Sovol dryer (`spool_1kg.py`). `hardware/filament_gauge/` is a go/no-go plate (1.80–2.00 mm holes) to find thick spots before loading (`filament_gauge.py`, CadQuery, STEP + STL + 3MF) |
| `Schematic/` | Gerbers and schematics |
| `parts-list-*.csv`, `BOM*.md`, `gen_bom_md.py` | Parts lists (EN + `.es`) and the generated BOM markdown |

## Hardware revisions

`PCB` define: `1405` (v1.4.5, DIY, public), `1501`, `1502`, `1503` (commercial).
1503 is the 1502 board with a 1:50 gearbox (others 1:46). Every firmware
release is built four times, once per `PCB`.

## Common tasks

- **Edit the web UI:** change `web_ui.h`, then `python3 Firmware/tools/check_web_ui.py`
  and `python3 Firmware/tools/gen_web_gzip.py`. Preview with
  `Firmware/tools/webui_preview.py` (mock) or `--device http://<ip>` (proxy).
- **Firmware release:** `Firmware/tools/release.sh <VERSION>` (e.g. `1609` = v1.6.9).
  It builds all four PCBs, rewrites `latest.json`, and updates file names in
  `Firmware/README.md`. Commit `petalot.ino`, the build dir and the README together.
- **App release:** `App/android/tools/release.sh <x.y>`. Commit `App/dist` and
  `App/android/app/build.gradle.kts` together.
- **BOM:** edit the `parts-list-*.csv` files (EN and `.es`), then run `gen_bom_md.py`.

## Conventions

- What gets shared: anything that is part of the PETALOT setup (firmware,
  test sketches, `hardware/` designs and tools) is committed and can be pushed,
  as long as the files are not large. Do not commit large generated files
  that a script can rebuild.
- Commit messages: `<area>: <imperative summary>`, lowercase. Areas in use:
  `firmware`, `web`, `display`, `wifi`, `app`, `docs`, `data`, `hardware`. Combine with `+`
  (`web+wifi:`). Releases are `firmware: vX.Y.Z` / `app: vX.Y`.
- Any user-facing string in the web UI or the app must be added in **all 12
  languages** (en, es, pt, fr, de, it, cs, ja, ko, ru, tr, zh). `check_web_ui.py`
  flags missing i18n keys in the UI.
- The UI is one raw string: a stray quote or unbalanced brace breaks it silently.
  Always run `check_web_ui.py` after editing it.
- Online updates (firmware and app) read from `function3d/petalot` on GitHub
  `master`, not from this repo's `origin`. A push here does not ship an update.

## Documentation flow

Docs are part of the change, not a follow-up. When a change lands, update the
docs it affects in the same commit:

| If you change... | Update |
| --- | --- |
| Firmware behaviour, settings, or a release | `Firmware/README.md` (release.sh handles file names only) |
| A tool in `Firmware/tools/` | `Firmware/tools/README.md` |
| Libraries or board setup | `Firmware/petalot/INSTALL_LIBRARIES.md` |
| Anything in the top-level README | `README.md`, `README_es.md` **and** `README_pt.md` together |
| Parts lists | the `.csv` **and** its `.es.csv`, then regenerate the BOM |
| Repo layout, build steps, or conventions | this `CLAUDE.md` |

Before finishing a task, check this table against the diff.

## Memory flow (for Claude)

Claude keeps a private memory outside the repo (see the memory instructions in
its system prompt). Split knowledge like this:

- **This file (checked in, shared):** anything another contributor or a fresh
  session needs to work in the repo: layout, commands, conventions, doc rules.
- **Memory (private, per user):** the user's preferences and feedback, current
  goals and in-flight work, decisions with their reasons, and external pointers
  that are not in the code or git history.
- **Neither:** what `git log` or the code already says.

At the end of a task: if a convention or workflow changed, update this file; if
you learned something about the user or the project's direction, save a memory.
