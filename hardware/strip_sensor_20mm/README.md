# Strip sensor for a 20 mm micro switch

A replacement for the PETALOT `strip sensor` part that takes the common 20 mm
roller-lever micro switch (KW11 type, about 20 × 10.3 × 6.4 mm) instead of the
13 mm one (KW10). The cap is the stock one.

![views](strip_sensor_20mm_views.png)

| File | Use |
| --- | --- |
| `strip_sensor_20mm.stl` | Print this. Upright, base on the bed, no supports |
| `strip_sensor_cap.stl` | Stock cap, unchanged |
| `strip_sensor_original.stl` | Stock part (Printables model 768657). The generator builds on it |
| `strip_sensor_20mm.py` | Generator. Switch dimensions are parameters at the top |

Regenerate: `python strip_sensor_20mm.py` (needs `manifold3d`, `trimesh`, `numpy`).

## What changed

- **Kept from the stock part:** the screw ear, at the same height (it sits on
  the wooden base), and the top block (roller window and the grooves the cap
  clips into). The cap fit was checked in the model: the clip overlap matches
  the original.
- **The top, and with it the strip path, is 7 mm higher** (`RAISE`). That is the
  minimum that keeps the 4 mm terminals above the wood.
- **New body:** 7 mm longer on the side opposite the ear, below the strip path.
  It has a pocket for the switch, room for the longer lever, and a wire exit at
  the bottom on one side.
- **Mounting:** two vertical slots, 3.2 mm wide, with ±1.5 mm of travel, for
  M2.5 × 16 screws and nuts. They are centred 9.75 mm apart, so they take
  switches with 9.5 or 10 mm hole spacing.

## Switch dimensions used

| Dimension | Value |
| --- | --- |
| Body | 20 × 10.3 × 6.4 mm |
| Holes | Ø2.5 mm, centred along the length, 2.9 mm from the terminal edge |
| Roller top at rest | 20 mm from the terminal edge |
| Terminals | 4 mm long |

## Assembly

1. Insert the switch from below: terminals down, lever up, roller on the ear side.
2. Fit the screws loosely.
3. Slide the switch until the roller, at rest, stands about 2 mm above the top
   face, into the cap's channel.
4. Tighten the screws.
5. Fit the cap, then check that a strip passing through clicks the switch.
