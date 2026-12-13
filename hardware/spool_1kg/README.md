# 1 kg spool, Elegoo size

Spool for the home-made PET filament that holds about 1 kg and has the outside
size of an Elegoo cardboard spool, so two fit side by side in the Sovol SH01
dryer. It replaces `hardware/spool_cc2/ --od 200`, which shrank the stock
spool evenly and only holds about 0.45 kg (Ø153 drum, 39 mm wide).

| | Value |
| --- | --- |
| Flange diameter | 200 mm |
| Winding (drum) diameter | 100 mm |
| Width between flanges | 43 mm (49 mm overall) |
| Bore | 53 mm (CC2 spool holder) |
| Capacity | ~960 cm³ of winding → **~1 kg of PET** (estimate, 0.75 packing) |
| Plastic | ~160 cm³, ~220 g rPET if printed solid |

Each flange is a 3 mm plate with:
- **two rings of hex windows** (11 mm across flats);
- a **solid 8 mm rim**, where the dryer rollers run;
- **anchor holes** (Ø2.6) to tie the filament ends: 8 next to the drum, 8 next to the rim;
- 3 windows between the bore and the drum.

## Parts

- `spool_1kg_a`: flange + drum + 3 screw bosses. Print flange-down, no supports.
- `spool_1kg_b`: flat flange with 3 screw holes.
- 3 × M3 × 30 screws (pan head) through B into the bosses of A. Each boss
  hole is 3.4 mm (clearance) for the first 15 mm and 2.6 mm for the next 12 mm,
  where the screw cuts its own thread. Other lengths: change `SCREW_L`.

There is a 3 mm hole in the drum next to flange A to start the filament.

## Run

```
python hardware/spool_1kg/spool_1kg.py
```

Writes `.step`, `.stl` and `.3mf` for both parts. All sizes are constants at the
top of the script.
