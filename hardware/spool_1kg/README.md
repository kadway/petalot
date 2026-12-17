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

## Wide version (Elegoo spool width)

```
python hardware/spool_1kg/spool_1kg.py --width 59
```

`--width W` sets the gap between the flanges. The Elegoo cardboard spool is
about 60 mm inside and 65 mm outside; 59 mm keeps the overall width at 65 mm
(two 3 mm plates), so it fits the dryer like the cardboard spool.

| | Default | `--width 59` |
| --- | --- | --- |
| Width between flanges | 43 mm | 59 mm |
| Overall width | 49 mm | 65 mm |
| Capacity | ~1 kg | ~1.36 kg (estimate, 0.75 packing) |
| Plastic | ~220 g | ~245 g |

The screws stay M3 × 30: they grip the top 12 mm of the bosses, which now run
the full 59 mm. Only part A changes; it is written as `spool_1kg_a_w59.*` and
is used with the same `spool_1kg_b`.

`spool_1kg_w59_rpet.3mf` is a ready Elegoo Slicer project for the CC2 with
home-made rPET: A and B on two plates, no brim, 3 walls, 25 % gyroid, nozzle
265 °C. It uses the filament diameter and flow of the older (8–9 mm strip)
spool: change them for other filament.
