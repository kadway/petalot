# PSU box (S-120-24)

A cover that houses the S-120-24 supply (24 V 5 A, 199 × 97.5 × 37.8 mm,
Finglai datasheet) beside the original PETALOT electronics box. It is open at
the bottom and screws to the wooden base, which closes it.

![box](psu_box_views.png)

## Files

| File | Use |
| --- | --- |
| `psu_box.stl` | Print this. Already upside down (top face on the bed), no supports needed |
| `psu_box_upright.stl` | Same part as it sits on the frame, for Blender / layout |
| `psu_box_views.png` | Renders of the box |
| `assembly_sketch.png` | Approximate layout of the whole machine |
| `psu_box.py` | Generator. All dimensions are parameters at the top |

Regenerate after changing a parameter (needs `pip install manifold3d trimesh numpy matplotlib`):

```
python hardware/psu_box/psu_box.py --sketch "<folder with the a1_petalot STL files>"
```

## Design

- **Size:** 247.4 × 112.3 × 50.2 mm, or 140.3 mm wide with the tabs. It fits a
  256 × 256 bed (Bambu A1) with about 4 mm to spare in length, so turn off brim
  and skirt.
- **Inside:** the PSU sits on the wood. There is 40 mm free at the terminal end
  for the IEC inlet body and wiring, 5 mm on each side and 10 mm above the PSU.
- **Holding the PSU:** ribs on the side walls and at the far end locate it with
  0.5 mm clearance. Four pads under the top press its edges down once the cover
  is screwed on. You can also fix it to the wood through its own M3 holes from
  below.
- **Back (IEC end):** a 47 × 28 mm cutout copied from the original Electronic
  Box, so the same IEC C14 inlet with switch and fuse from the BOM snaps in.
  The end wall is 2 mm thick for the snap clips. Next to it is a 12.5 mm hole
  for a PG7 cable gland, which carries the 24 V output.
- **Vents:** 3 mm slots on top over the PSU, low and high rows on both long
  sides (cool air in low, warm air out high), and slots on the far end.
- **Mounting:** six tabs, three per long side. Each has a 4.5 mm countersunk
  hole for 4 mm wood screws (for example 4 × 16 mm). The 45° gussets let the
  box print upside down without supports.

## Mains wiring

- **Protective earth:** connect IEC earth to the PSU ⏚ terminal. The PSU's
  metal case relies on it.
- **Input voltage switch:** set the PSU to **220 V** before the first power-on.
  On 110 V it is damaged by 230 V mains.
- **Fuse:** a 2–3 A slow-blow fuse in the IEC holder suits a 120 W supply on
  230 V.
- **Insulation:** put heat-shrink over the IEC spade terminals.
- **Before powering:** check that the wood fully closes the bottom and that no
  mains conductor can touch it through a vent.

## Assumptions to check

- **Wooden base thickness:** 20 mm is assumed. It only affects the sketch.
- **Layout:** the PSU box sits beside the electronics box, with its IEC end on
  the same side as the original socket. The 24 V cable runs from the gland into
  the electronics box through the old socket hole, which needs a small blanking
  plate with a hole or gland.
