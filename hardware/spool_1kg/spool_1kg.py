"""1 kg spool, Elegoo size (Ø200), for home-made PET filament.

Two prints joined by 3 M3 screws:
  A: flange + Ø100 drum (43 mm between flanges) + 3 screw bosses inside the drum
  B: flange only
Flanges are 3 mm plates with a hex pattern, a solid rim (the dryer rollers run
on it) and anchor holes for the filament ends. Bore 53 mm fits the CC2 holder.

    python hardware/spool_1kg/spool_1kg.py [--width 59]

Writes spool_1kg_a / spool_1kg_b as .step/.stl/.3mf next to this script.
--width W sets the gap between the flanges (default 43). Only part A changes, so
only A is written, with a _w<W> suffix (spool_1kg_a_w59...); B is the same part.
"""
import os, math, argparse
import pyparsing
pyparsing.DelimitedList = pyparsing.delimited_list   # cadquery 2.8 vs pyparsing 3.0.9
import cadquery as cq

OD = 200.0          # flange diameter (Elegoo cardboard spool)
DRUM_D = 100.0      # winding diameter
DRUM_WALL = 3.0
WIDTH = 43.0        # between the flanges
PLATE = 3.0         # flange thickness
BORE = 53.0         # CC2 spool holder
HUB_WALL = 3.0      # ring around the bore

RIM = 8.0           # solid band at the edge (dryer rollers)
HEX_AF = 11.0       # hex holes, across flats
HEX_WEB = 2.6       # plastic between hexes
DRUM_BAND = 5.0     # solid band outside the drum

ANCHOR_D = 2.6      # holes to tie the filament ends
ANCHOR_N = 8        # per ring, near the drum and near the rim

SCREW_R = 45.0      # screw circle (bosses merge into the drum wall)
BOSS_D = 9.0
SCREW_TAP = 2.6     # M3 into plastic
SCREW_CLEAR = 3.4
SCREW_L = 30.0      # M3 x 30 (under the head)
SCREW_GRIP = 12.0   # threaded length in the boss; above it the hole is clearance
N_SCREWS = 3

HERE = os.path.dirname(os.path.abspath(__file__))
R_DRUM_IN = DRUM_D / 2 - DRUM_WALL
R_ANCH_IN = DRUM_D / 2 + DRUM_BAND + 1.5        # 56.5
R_ANCH_OUT = OD / 2 - RIM / 2                   # 96
HEX_BAND = (R_ANCH_IN + ANCHOR_D / 2 + HEX_WEB, OD / 2 - RIM - HEX_WEB)


def hex_centres():
    """Two staggered rings of hexes filling HEX_BAND (as many as fit)."""
    rc = HEX_AF / math.sqrt(3)        # circumradius
    r_in = HEX_BAND[0] + rc
    r_out = HEX_BAND[1] - rc
    out = []
    for k, r in enumerate((r_in, r_out)):
        n = int(2 * math.pi * r / (HEX_AF + HEX_WEB))
        out += ring(n, r, 180.0 / n * k)
    return out


def ring(n, r, phase=0.0):
    return [(r * math.cos(math.radians(phase + 360 * k / n)),
             r * math.sin(math.radians(phase + 360 * k / n))) for k in range(n)]


def flange(screw_holes):
    f = (cq.Workplane("XY").circle(OD / 2).circle(BORE / 2).extrude(PLATE))
    rc = HEX_AF / math.sqrt(3)
    # hexes with flats facing the radial direction look like the Elegoo windows
    f = f.cut(cq.Workplane("XY").workplane(offset=-1).pushPoints(hex_centres())
              .polygon(6, 2 * rc).extrude(PLATE + 2))
    pts = ring(ANCHOR_N, R_ANCH_IN, 360 / ANCHOR_N / 2) + ring(ANCHOR_N, R_ANCH_OUT)
    f = f.cut(cq.Workplane("XY").workplane(offset=-1).pushPoints(pts)
              .circle(ANCHOR_D / 2).extrude(PLATE + 2))
    # 3 lightening windows between the bore ring and the drum, clear of screws
    r0, r1 = BORE / 2 + HUB_WALL, R_DRUM_IN - 1.0
    for k in range(N_SCREWS):
        a0 = 360 * k / N_SCREWS + 18
        a1 = 360 * (k + 1) / N_SCREWS - 18
        win = (cq.Workplane("XY").workplane(offset=-1)
               .moveTo(r0 * math.cos(math.radians(a0)), r0 * math.sin(math.radians(a0)))
               .lineTo(r1 * math.cos(math.radians(a0)), r1 * math.sin(math.radians(a0)))
               .threePointArc((r1 * math.cos(math.radians((a0 + a1) / 2)), r1 * math.sin(math.radians((a0 + a1) / 2))),
                              (r1 * math.cos(math.radians(a1)), r1 * math.sin(math.radians(a1))))
               .lineTo(r0 * math.cos(math.radians(a1)), r0 * math.sin(math.radians(a1)))
               .threePointArc((r0 * math.cos(math.radians((a0 + a1) / 2)), r0 * math.sin(math.radians((a0 + a1) / 2))),
                              (r0 * math.cos(math.radians(a0)), r0 * math.sin(math.radians(a0))))
               .close().extrude(PLATE + 2))
        f = f.cut(win)
    if screw_holes:
        f = f.cut(cq.Workplane("XY").workplane(offset=-1).pushPoints(ring(N_SCREWS, SCREW_R))
                  .circle(SCREW_CLEAR / 2).extrude(PLATE + 2))
    return f


def part_a():
    f = flange(False)
    drum = (cq.Workplane("XY").workplane(offset=PLATE)
            .circle(DRUM_D / 2).circle(R_DRUM_IN).extrude(WIDTH))
    bosses = (cq.Workplane("XY").workplane(offset=PLATE).pushPoints(ring(N_SCREWS, SCREW_R))
              .circle(BOSS_D / 2).extrude(WIDTH))
    a = f.union(drum).union(bosses)
    # keep the bosses inside the drum (trim what pokes through the outside)
    a = a.cut(cq.Workplane("XY").workplane(offset=PLATE)
              .circle(OD).circle(DRUM_D / 2).extrude(WIDTH + 1))
    top = PLATE + WIDTH                       # where flange B sits
    tip = top - (SCREW_L - PLATE)             # screw tip
    a = a.cut(cq.Workplane("XY").workplane(offset=tip - 2).pushPoints(ring(N_SCREWS, SCREW_R))
              .circle(SCREW_TAP / 2).extrude(top - tip + 3))
    a = a.cut(cq.Workplane("XY").workplane(offset=tip + SCREW_GRIP).pushPoints(ring(N_SCREWS, SCREW_R))
              .circle(SCREW_CLEAR / 2).extrude(top - tip))
    # slot in the drum to start the filament: 3 mm hole next to flange A
    # (at 60 deg, between two screw bosses)
    a = a.cut(cq.Workplane("YZ").workplane(offset=0)
              .center(0, PLATE + 4).circle(1.5).extrude(OD)
              .rotate((0, 0, 0), (0, 0, 1), 60))
    return a


def part_b():
    return flange(True)


def main(sfx=""):
    a, b = part_a(), part_b()
    for name, part in (("spool_1kg_a" + sfx, a), ("spool_1kg_b", b))[:1 if sfx else 2]:
        cq.exporters.export(part, os.path.join(HERE, name + ".stl"), tolerance=0.03, angularTolerance=0.15)
        cq.exporters.export(part, os.path.join(HERE, name + ".step"))
        cq.exporters.export(part, os.path.join(HERE, name + ".3mf"), tolerance=0.03, angularTolerance=0.15)
    va, vb = a.val().Volume() / 1000, b.val().Volume() / 1000
    cap = math.pi / 4 * ((OD - 4) ** 2 - DRUM_D ** 2) * WIDTH / 1000
    print("hexes per flange %d; A %.0f cm3, B %.0f cm3 (~%.0f g rPET solid)"
          % (len(hex_centres()), va, vb, (va + vb) * 1.38))
    print("winding volume %.0f cm3 -> ~%.2f kg PET at 0.75 packing"
          % (cap, cap * 0.75 * 1.38 / 1000))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=float, help="gap between the flanges in mm (default %g)" % WIDTH)
    w = ap.parse_args().width
    if w:
        WIDTH = w
    print("width %g mm between flanges, %g mm overall" % (WIDTH, WIDTH + 2 * PLATE))
    main("_w%g" % w if w else "")
