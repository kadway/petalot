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
