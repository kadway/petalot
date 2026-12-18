# Spool for the CC2 spool holder

The 3-arm spool core ("Part Studio 1 Copy 1 - Part 3") had to be scaled to 90 %
to fit the print bed, which shrank its hub bore from 27 mm to 24.3 mm. It did
not fit the CC2 spool holder.

`spool_cc2.py` takes the core from the project 3MF, keeps the 90 % scale, and
re-bores the hub to **53.0 mm**, the inner diameter of the reference
"Spool - 14cm" (Part 1 tube; Part 2 slides over it at 55.6 mm). A new
2.6 mm ring is added around the bore and the three arms join it.

| | Before (90 %) | After |
| --- | --- | --- |
| Bore | 24.3 mm | 53.0 mm |
| Hub wall | 2.3 mm | 2.6 mm |
| Size | 153.5 x 133.2 x 31.5 mm | same |

## Flanges

The two flanges ("Part Studio 1 - Part 1" and "Part 2", left and right) had an
open hex lattice that gave the stiff rPET strand nothing to hold on to. The
script fills the flange plate solid (same 2.2 mm thickness, stiffer than the
lattice) and cuts, at the 90 % size:

| Ring | Radius | Count | Size | Purpose |
| --- | --- | --- | --- | --- |
| Round holes | 94.5 mm | 48 | 2.6 mm | weave the start of the strand, next to the drum |
| Small hexes | 101 mm | 79 | 5 mm across flats | lighten the plate, >= 2.2 mm web |
| Round holes | 107.5 mm | 48 (offset half a pitch) | 2.6 mm | weave the end of the strand, next to the rim |

All of these are constants at the top of the script (`HOLE_*`, `HEX_*`).

## Run

```
python hardware/spool_cc2/spool_cc2.py my_spool.3mf
```

Outputs `spool_core_cc2.stl`, `spool_flange_1_cc2.stl`, `spool_flange_2_cc2.stl`
(here) and `my_spool_cc2.3mf` (the same project with the three
meshes replaced and their scale set back to 100 %, since the meshes already
carry the 90 %). Change `BORE` or `WALL` at the top of the
script to adjust the fit.

## 200 mm version (Elegoo spool size, fits the Sovol SH01 dryer)

> Holds only about 0.45 kg (Ø153 drum, 39 mm wide). For a 1 kg spool of the
> same size use `hardware/spool_1kg/`.

```
python hardware/spool_cc2/spool_cc2.py my_spool.3mf --od 200
```

`--od D` shrinks the whole spool in X/Y only, so the flanges are D mm across.
200 mm matches the Elegoo 1 kg cardboard spools. The width (about 43 mm
assembled), the plate thickness, the hole and hex sizes and the 53 mm bore
stay the same, so it still fits the CC2 holder. The hole rings move in with the
flange (24 holes fewer, 69 hexes) and the webs between holes and hexes drop to
about 1.4 mm.

| | Stock | `--od 200` |
| --- | --- | --- |
| Flange diameter | 229.5 mm | 200 mm |
| Drum (winding) diameter | ~176 mm | ~153 mm |
| Winding depth | ~27 mm | ~23 mm |
| Core | 153.5 x 133.2 x 31.5 mm | 133.8 x 116.1 x 31.5 mm |

Outputs: `spool_core_cc2_od200.stl`, `spool_flange_1_cc2_od200.stl`,
`spool_flange_2_cc2_od200.stl` and `my_spool_cc2_od200.3mf`.

### Clips

The two flange drums are joined by **4 small C clips** ("Part Studio 1 Copy 1 -
Part 4"), one through each of the 4 windows in the drums (0/90/180/270°). Every
run writes the clip as `spool_clip_cc2.stl` (stock 90 % size, print 4); the
3MF projects already have the 4 copies on the plate.

Scaling for `--od` would make the windows 3.9 mm wide, too narrow for the
4.28 mm clip, so the script cuts them back to the stock 4.44 mm (`WIN_*`
constants). The same clips fit both sizes. On the 200 mm spool the drum wall is
1.4 mm instead of 1.6 mm, so the jaws stick out about 0.2 mm.

## Wider version (Elegoo spool width)

```
python hardware/spool_cc2/spool_cc2.py my_spool.3mf --od 200 --width 60
```

`--width W` sets the gap between the two flange plates (stock about 40 mm,
44.4 mm overall). The Elegoo cardboard spool is about 60 mm inside and 65 mm
outside. Each flange drum is cut in a stretch of plain wall and its free end
moved out by `(W - 40) / 2` (10 mm for 60), so the clip windows stay at the
same distance from the joint and the stock clips still fit. The core is
stretched the same way at both ends (31.5 → 51.5 mm), so it still spans the
joint with 4.3 mm free at each plate. Plates, holes and hexes do not change.
The cut planes are in `SPLIT`.

| | `--od 200` | `--od 200 --width 60` |
| --- | --- | --- |
| Inner width | 40 mm | 60 mm |
| Overall width | 44.4 mm | 64.4 mm |
| Flange parts (height) | 21.6 / 22.8 mm | 31.6 / 32.8 mm |
| Core height | 31.5 mm | 51.5 mm |
| Capacity (estimate) | ~0.45 kg | ~0.7 kg |

Outputs: `spool_core_cc2_od200_w60.stl`, `spool_flange_1_cc2_od200_w60.stl`,
`spool_flange_2_cc2_od200_w60.stl` and `my_spool_cc2_od200_w60.3mf`.
`--width` also works without `--od`.
