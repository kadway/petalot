# Filament gauge (go/no-go)

Pull PETALOT filament through a hole before loading it. Thick spots stop
here instead of jamming the extruder.

80 x 22 x 6 mm plate with five holes, 1.80 / 1.85 / 1.90 / 1.95 / 2.00 mm,
each engraved with its size. Every hole is a 2 mm straight land between two
cones (6 mm mouth), so the filament goes in from either side without
scraping. The 4.2 mm hole at the end is for a screw or zip tie, to fix the
gauge in the filament path ahead of the extruder.

| File | What |
| --- | --- |
| `filament_gauge.py` | Parametric source (CadQuery). Sizes at the top |
| `filament_gauge.step` | Solid for CAD |
| `filament_gauge.stl`, `.3mf` | For the slicer, flat on the plate |
| `filament_gauge_cc2_petg.3mf` | Print-ready Elegoo Slicer project for the Centauri Carbon 2: PETG, 3 walls, 40 % gyroid, no brim, X-Y hole compensation +0.1 mm |

## Calibrate before use

Small printed holes come out 0.1 to 0.2 mm narrow, so the engraved number is
the nominal size, not the real one. Find the hole that really measures
~1.9 mm:

- Push the shank of a 1.9 mm drill bit through the holes. The first one it
  slides through is your 1.9 mm hole. Or ream the 1.90 hole with that bit.
- Or use good commercial 1.75 mm filament. It should slide freely through
  the hole you pick.

Mark the hole you pick. To get the holes closer to nominal, set the slicer's
X-Y hole compensation to about +0.1 mm.

## Use

Pull the filament through the chosen hole while winding or before loading.
Where it catches, cut out the thick spot. Print flat, 0.2 mm layers, any
material.

```
python hardware/filament_gauge/filament_gauge.py
```
