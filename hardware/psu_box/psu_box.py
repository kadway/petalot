#!/usr/bin/env python3
"""Generate the PSU cover box for the S-120-24 supply, plus preview images.

    python hardware/psu_box/psu_box.py [--sketch PATH_TO_a1_petalot_stl]

Writes, next to this script:
    psu_box.stl          print-ready (upside down: top face on the bed, no supports)
    psu_box_upright.stl  same part as it sits on the frame, for Blender/assembly
    psu_box_views.png    renders of the box
    assembly_sketch.png  approximate layout of the whole machine (needs --sketch)

Requires: pip install manifold3d trimesh numpy matplotlib
All dimensions in mm. Coordinates (upright): x = length (IEC end at x=0),
y = width, z = height (z=0 is the wooden frame).
"""
import argparse
import os

import numpy as np
from manifold3d import Manifold

HERE = os.path.dirname(os.path.abspath(__file__))

# --- Power supply: S-120-24 (Finglai datasheet drawing) ---------------------
PSU_L, PSU_W, PSU_H = 199.0, 97.5, 37.8

# --- Box ---------------------------------------------------------------------
WALL = 2.4          # side walls, far end wall and top
END_WALL = 2.0      # IEC end: snap-in sockets want a thin panel (original box: 2 mm)
GAP_TERMINALS = 40  # free space at the terminal end for the IEC body and wiring
GAP_FAR = 4         # free space at the far end
GAP_SIDE = 5        # free space on each long side
GAP_TOP = 10        # free space above the PSU (air)

IN_L = GAP_TERMINALS + PSU_L + GAP_FAR
IN_W = PSU_W + 2 * GAP_SIDE
IN_H = PSU_H + GAP_TOP
L = END_WALL + IN_L + WALL
W = IN_W + 2 * WALL
H = IN_H + WALL

PSU_X0 = END_WALL + GAP_TERMINALS
PSU_Y0 = WALL + GAP_SIDE

# IEC C14 inlet with switch + fuse (BOM part). Cutout copied from the original
# PETALOT Electronic Box: 47 x 28 mm.
IEC_W, IEC_H = 47.0, 28.0
IEC_Y, IEC_Z = 38.0, 24.0          # cutout centre on the end wall
GLAND_D, GLAND_Y, GLAND_Z = 12.5, 88.0, 24.0   # PG7 cable gland for the 24 V output

# Mounting tabs for wood screws (about 4 mm)
TAB_OUT, TAB_LEN, TAB_T = 14.0, 24.0, 4.0
TAB_X = (35.0, L / 2, L - 35.0)
SCREW_D, CSK_D = 4.5, 9.0
GUSSET_T = 3.0

# Vents
SLOT = 3.0
VENT_PITCH_TOP = 7.0
VENT_PITCH_SIDE = 8.0
VENT_X0, VENT_X1 = 55.0, L - 15.0

SEG = 48


def cube(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl_x(d, y, z, x0=-5, x1=10, seg=SEG):
    return Manifold.cylinder(x1 - x0, d / 2, d / 2, seg).rotate([0, 90, 0]).translate([x0, y, z])


def build():
    box = cube(0, 0, 0, L, W, H) - cube(END_WALL, WALL, -1, L - WALL, W - WALL, IN_H)

    cut = []
    # IEC socket and cable gland on the end wall (x = 0)
    cut.append(cube(-1, IEC_Y - IEC_W / 2, IEC_Z - IEC_H / 2, END_WALL + 1, IEC_Y + IEC_W / 2, IEC_Z + IEC_H / 2))
    cut.append(cyl_x(GLAND_D, GLAND_Y, GLAND_Z))

    # Top vents: two rows of slots across the width, over the PSU
    x = VENT_X0
    while x + SLOT <= VENT_X1:
        for y0, y1 in ((18.0, W / 2 - 4), (W / 2 + 4, W - 18.0)):
            cut.append(cube(x, y0, IN_H - 1, x + SLOT, y1, H + 1))
        x += VENT_PITCH_TOP

    # Side vents: low row (intake) and high row (exhaust), clear of the tabs
    x = VENT_X0
    while x + SLOT <= VENT_X1:
        if all(abs(x + SLOT / 2 - tx) > TAB_LEN / 2 + GUSSET_T + 4 for tx in TAB_X):
            for z0, z1 in ((8.0, 20.0), (28.0, 42.0)):
                cut.append(cube(x, -1, z0, x + SLOT, WALL + 1, z1))
                cut.append(cube(x, W - WALL - 1, z0, x + SLOT, W + 1, z1))
        x += VENT_PITCH_SIDE

    # Far end vents
    y = 20.0
    while y + SLOT <= W - 20:
        cut.append(cube(L - WALL - 1, y, 8.0, L + 1, y + SLOT, 42.0))
        y += VENT_PITCH_SIDE

    box = box - Manifold.compose(cut)

    add = []
    # Locating ribs on the long walls (0.5 mm clearance to the PSU)
    for rx in (PSU_X0 + 20, PSU_X0 + PSU_L / 2, PSU_X0 + PSU_L - 20):
        add.append(cube(rx - 1, WALL - 0.01, 0, rx + 1, PSU_Y0 - 0.5, 30))
        add.append(cube(rx - 1, PSU_Y0 + PSU_W + 0.5, 0, rx + 1, W - WALL + 0.01, 30))
    # Far end stops
    for ry in (PSU_Y0 + 25, PSU_Y0 + PSU_W - 25):
        add.append(cube(PSU_X0 + PSU_L + 0.5, ry - 1, 0, L - WALL + 0.01, ry + 1, 30))
    # Hold-down pads from the top onto the PSU edges (0.5 mm clearance)
    for px in (PSU_X0 + 8, PSU_X0 + PSU_L - 8):
        for py in (PSU_Y0 + 4, PSU_Y0 + PSU_W - 4):
            add.append(cube(px - 4, py - 3, PSU_H + 0.5, px + 4, py + 3, IN_H + 0.01))

    # Mounting tabs with gussets (gussets let it print upside down without supports)
    for tx in TAB_X:
        for side in (-1, 1):
            if side < 0:
                ty0, ty1, wall_y = -TAB_OUT, 0.01, 0.0
            else:
                ty0, ty1, wall_y = W - 0.01, W + TAB_OUT, W
            tab = cube(tx - TAB_LEN / 2, ty0, 0, tx + TAB_LEN / 2, ty1, TAB_T)
            hy = wall_y + side * TAB_OUT / 2
            hole = Manifold.cylinder(TAB_T + 2, SCREW_D / 2, SCREW_D / 2, SEG).translate([tx, hy, -1])
            csk = Manifold.cylinder(CSK_D / 2 - SCREW_D / 2 + 0.01, SCREW_D / 2, CSK_D / 2, SEG) \
                .translate([tx, hy, TAB_T - (CSK_D / 2 - SCREW_D / 2)])
            tab = tab - hole - csk
            add.append(tab)
            for gx in (tx - TAB_LEN / 2, tx + TAB_LEN / 2 - GUSSET_T):
                at_wall = cube(gx, wall_y - 0.01 if side > 0 else wall_y - 0.01, TAB_T,
                               gx + GUSSET_T, wall_y + 0.01, TAB_T + TAB_OUT)
                at_edge = cube(gx, wall_y + side * TAB_OUT - (0.01 if side > 0 else 0),
                               TAB_T - 0.01, gx + GUSSET_T,
                               wall_y + side * TAB_OUT + (0 if side > 0 else 0.01), TAB_T)
                add.append(Manifold.batch_hull([at_wall, at_edge]))

    return box + Manifold.compose(add)


def to_trimesh(m):
    import trimesh
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


# --- Rendering -----------------------------------------------------------------
# A small orthographic painter's renderer on top of matplotlib 2D: faces are
# back-face culled and sorted by depth, so overlapping parts draw correctly.
LIGHT = np.array([0.35, -0.55, 0.85]) / np.linalg.norm([0.35, -0.55, 0.85])
GREEN, YELLOW, WOOD, GREY = (0.35, 0.78, 0.35), (0.95, 0.74, 0.2), (0.86, 0.66, 0.38), (0.72, 0.72, 0.74)


def camera(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])  # towards the camera
    r = np.cross(-d, [0, 0, 1])
    r /= np.linalg.norm(r)
    u = np.cross(r, -d)
    return d, r, u


def render(ax, items, elev, azim, lines=(), labels=()):
    """items: (triangles, rgb, alpha, cull). lines: (points, color). labels: (text, point, (dx, dy))."""
    from matplotlib.collections import PolyCollection
    d, r, u = camera(elev, azim)
    polys, cols, depth = [], [], []
    for tris, rgb, alpha, cull in items:
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        keep = (n @ d > 0) if cull else np.ones(len(tris), bool)
        t, n = tris[keep], n[keep]
        k = 0.42 + 0.58 * np.clip(n @ LIGHT if cull else np.abs(n @ LIGHT), 0, 1)
        c = np.clip(np.array(rgb)[None, :] * k[:, None], 0, 1)
        polys.append(np.stack([t @ r, t @ u], axis=-1))
        cols.append(np.c_[c, np.full(len(c), alpha)])
        depth.append((t @ d).mean(axis=1))
    polys, cols, depth = np.concatenate(polys), np.concatenate(cols), np.concatenate(depth)
    order = np.argsort(depth)
    ax.add_collection(PolyCollection(polys[order], facecolors=cols[order], edgecolors=cols[order], linewidths=0.25))
    for pts, color in lines:
        p = np.asarray(pts, float)
        ax.plot(p @ r, p @ u, color=color, lw=3, solid_capstyle='round', zorder=5)
    for text, pt, (dx, dy) in labels:
        p = np.asarray(pt, float)
        xy = (p @ r, p @ u)
        ax.annotate(text, xy, xytext=(xy[0] + dx, xy[1] + dy), fontsize=11, zorder=6,
                    arrowprops=dict(arrowstyle='->', color='black', lw=1),
                    bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='0.6', alpha=0.9))
    ax.set_aspect('equal')
    ax.autoscale_view()
    ax.margins(0.12)
    ax.set_axis_off()


def block_tris(x0, y0, z0, x1, y1, z1):
    return to_trimesh(cube(x0, y0, z0, x1, y1, z1)).triangles


def cyl_tris(d, length, cx, cy, cz, axis='y'):
    m = Manifold.cylinder(length, d / 2, d / 2, 48)
    m = m.rotate([-90, 0, 0] if axis == 'y' else [0, 90, 0])
    return to_trimesh(m.translate([cx, cy, cz])).triangles


def render_box(box_tm, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = box_tm.triangles
    psu = block_tris(PSU_X0, PSU_Y0, 0, PSU_X0 + PSU_L, PSU_Y0 + PSU_W, PSU_H)
    tab_pt = (TAB_X[0], -TAB_OUT / 2, TAB_T)
    fig, axs = plt.subplots(2, 2, figsize=(18, 12))
    render(axs[0, 0], [(t, YELLOW, 1, True)], 28, 215, labels=[
        ("IEC inlet, switch + fuse\n(47 x 28 mm cutout)", (0, IEC_Y, IEC_Z + IEC_H / 2), (-60, 70)),
        ("PG7 gland: 24 V out", (0, GLAND_Y, GLAND_Z + GLAND_D / 2), (-120, 30)),
        ("wood-screw tab (6x)", tab_pt, (40, -50))])
    axs[0, 0].set_title("back (IEC end)")
    render(axs[0, 1], [(t, YELLOW, 1, True)], 28, 35, labels=[
        ("side vents: low intake,\nhigh exhaust", (150, W, 35), (40, 60)),
        ("far-end vents", (L, W / 2, 40), (30, 50))])
    axs[0, 1].set_title("front (far end)")
    render(axs[1, 0], [(t, YELLOW, 1, True)], 89, 270, labels=[
        ("top vents over the PSU", (150, W / 2, H), (60, 90))])
    axs[1, 0].set_title("top")
    render(axs[1, 1], [(psu, GREY, 1, True), (t, YELLOW, 0.28, False)], 30, 235, labels=[
        ("S-120-24 (199 x 97.5 x 37.8)", (PSU_X0 + 100, PSU_Y0 + PSU_W / 2, PSU_H), (-40, 90)),
        ("40 mm for IEC body + wiring", (END_WALL + 20, W / 2, 10), (-140, -40))])
    axs[1, 1].set_title("PSU inside (cover transparent)")
    fig.suptitle("PSU box for S-120-24: %.0f x %.0f x %.0f mm, %.0f mm wide with tabs"
                 % (L, W, H, W + 2 * TAB_OUT), fontsize=15)
    plt.tight_layout()
    plt.savefig(path, dpi=80)
    plt.close(fig)


def render_assembly(box_tm, stl_dir, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import trimesh

    PLANK_T = 20.0          # board thickness (assumed)
    PLANK_L, PLANK_W = 590.0, 70.0
    GAP = 12.0
    PSU_BOX_Y = PLANK_W + 3 + GAP + TAB_OUT
    PAD_L, PAD_W = 265.0, PSU_BOX_Y + W + TAB_OUT + 8

    items = []
    # Wooden base: original 590 x 70 plank + new wider board under both boxes
    items.append((block_tris(0, 0, 0, PLANK_L, PLANK_W, PLANK_T), WOOD, 1, True))
    items.append((block_tris(-8, -8, -18, PAD_L, PAD_W, 0), (0.78, 0.57, 0.31), 1, True))
    # Hotend block (35 mm long, 280 mm from the electronics end) and hotend
    items.append((block_tris(280, 0, PLANK_T, 315, PLANK_W, PLANK_T + 30), WOOD, 1, True))
    items.append((block_tris(291, 25, PLANK_T + 30, 304, 45, PLANK_T + 52), GREY, 1, True))
    # Original electronics box (real STL)
    eb = trimesh.load(os.path.join(stl_dir, "Electronic Box_noinsert.stl"))
    eb.apply_translation(-eb.bounds[0])
    eb.apply_translation([0, (PLANK_W - eb.extents[1]) / 2, PLANK_T])
    items.append((eb.triangles, GREEN, 1, True))
    # Spool on top of the electronics box
    sz = PLANK_T + 51 + 75
    for y in (PLANK_W / 2 - 27, PLANK_W / 2 + 23):
        items.append((cyl_tris(140, 4, 105, y, sz, 'y'), (0.3, 0.7, 0.3), 1, True))
    items.append((cyl_tris(60, 46, 105, PLANK_W / 2 - 23, sz, 'y'), (0.28, 0.62, 0.28), 1, True))
    # New PSU box beside it, IEC end at the same (back) end as the original socket
    pb = box_tm.copy()
    pb.apply_translation([0, PSU_BOX_Y, 0])
    items.append((pb.triangles, YELLOW, 1, True))
    # Winder at the far end: side plates, large gear, motor
    for y in (6, 55):
        items.append((block_tris(440, y, PLANK_T, 581, y + 9, PLANK_T + 115), GREEN, 1, True))
    items.append((cyl_tris(152, 6, 510, 40, PLANK_T + 92, 'y'), (0.25, 0.6, 0.25), 1, True))
    items.append((block_tris(468, -44, PLANK_T + 40, 510, -2, PLANK_T + 82), (0.15, 0.15, 0.15), 1, True))

    cable = [(-1, PSU_BOX_Y + GLAND_Y, GLAND_Z), (-25, PSU_BOX_Y + GLAND_Y, GLAND_Z),
             (-25, PLANK_W / 2, PLANK_T + 26), (-1, PLANK_W / 2, PLANK_T + 26)]
    labels_back = [
        ("new PSU box\n(S-120-24 inside)", (120, PSU_BOX_Y + W / 2, H), (-60, 140)),
        ("IEC inlet + switch", (0, PSU_BOX_Y + IEC_Y, IEC_Z + IEC_H / 2), (-200, 60)),
        ("24 V cable via gland into the\nold socket hole (blanking plate)", cable[2], (-260, -40)),
        ("original electronics box:\nNodeMCU, A4988, MOSFET, buck", (60, 5, PLANK_T + 45), (-160, -110)),
        ("hotend block", (297, 0, PLANK_T + 40), (40, 80)),
        ("winder + motor", (510, 0, PLANK_T + 110), (40, 40)),
    ]
    fig, axs = plt.subplots(2, 1, figsize=(20, 22))
    render(axs[0], items, 26, 222, lines=[(cable, 'red')], labels=labels_back)
    axs[0].set_title("from the back (power end)", fontsize=14)
    render(axs[1], items, 89, 270, lines=[(cable, 'red')], labels=[
        ("PSU box %.0f x %.0f (%.0f with tabs)" % (L, W, W + 2 * TAB_OUT), (120, PSU_BOX_Y + W / 2, H), (40, 120)),
        ("board ~%.0f x %.0f under both boxes" % (PAD_L + 8, PAD_W + 8), (PAD_L, PAD_W, 0), (60, 60)),
        ("original plank 590 x 70", (420, PLANK_W / 2, PLANK_T), (0, 120)),
    ])
    axs[1].set_title("top view", fontsize=14)
    fig.suptitle("PETALOT custom build, approximate layout\n"
                 "green = original printed parts, yellow = new PSU box, red = 24 V cable", fontsize=16)
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    plt.savefig(path, dpi=75)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sketch", help="folder with the converted a1_petalot STL files")
    args = ap.parse_args()

    box = build()
    tm = to_trimesh(box)
    print("upright: %.1f x %.1f x %.1f mm, watertight=%s, %d triangles"
          % (*tm.extents, tm.is_watertight, len(tm.faces)))
    tm.export(os.path.join(HERE, "psu_box_upright.stl"))
    pr = tm.copy()
    pr.apply_transform(np.diag([1, -1, -1, 1]))      # 180 deg about x: top face down
    pr.apply_translation(-pr.bounds[0])
    pr.export(os.path.join(HERE, "psu_box.stl"))
    render_box(tm, os.path.join(HERE, "psu_box_views.png"))
    if args.sketch:
        render_assembly(tm, args.sketch, os.path.join(HERE, "assembly_sketch.png"))
    print("written to", HERE)
