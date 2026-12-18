"""Re-bore the 3-arm spool core so it fits the CC2 spool holder.

Reads the core ("Part Studio 1 Copy 1 - Part 3.stl") from the Bambu/Orca 3MF,
applies the 90 % scale, cuts the hub to the bore of the reference
"Spool - 14cm" (53.0 mm) and adds a new ring around it.

    python hardware/spool_cc2/spool_cc2.py my_spool.3mf [--od 200]

Writes spool_core_cc2.stl next to this script and <input>_cc2.3mf next to the
input (same project, core mesh replaced, scale set back to 100 %).

--od D shrinks the spool in X/Y only so the flanges are D mm across (200 =
the Elegoo 1 kg cardboard spool, which fits the Sovol SH01 dryer). Width,
plate thickness, hole size and the 53 mm bore stay the same. Outputs get an
_od<D> suffix.

--width W stretches the drums (and the core) in Z so the flanges are W mm
apart on the inside (stock about 40 mm; the Elegoo spool is about 60). Plates,
windows and clips keep their size. Outputs get a _w<W> suffix.
"""
import sys, os, re, zipfile, argparse
import numpy as np, trimesh, manifold3d as mf

SCALE = 0.9        # scale the core was printed at
BORE = 53.0        # inner diameter of the reference spool (Part 1 tube)
WALL = 2.6         # new ring wall (original hub wall at 100 %)
CORE_MESH_ID = "9"     # mesh object of the core in 3D/3dmodel.model
CORE_ITEM_ID = "10"    # build item that places it

# Flanges ("Part Studio 1 - Part 1/2"): mesh id -> build item id
FLANGES = {"1": "2", "5": "6"}
# All sizes below are final (after SCALE), in mm, radius from the spool axis.
HOLE_D = 2.6           # round holes for 1.75 mm rPET, to weave the strand
HOLE_R_IN = 94.5       # inner ring, next to the drum: anchors the start
HOLE_R_OUT = 107.5     # outer ring, next to the rim: anchors the end
HOLE_N = 48            # holes per ring
HEX_AF = 5.0           # small hex strip, across flats
HEX_R = 101.0
HEX_WEB = 2.2          # material between hexes
FILL_R = (88.5, 111.5) # band of the flange that is filled solid first

# Clips ("Part Studio 1 Copy 1 - Part 4", 4 per spool) join the two drums
# through a window in each drum at 0/90/180/270 deg. --od narrows the windows
# with everything else, so they are cut back to the stock width and the stock
# clip still fits (its jaws stick out ~0.2 mm past the thinner drum wall).
CLIP_MESH_ID = "3"
WIN_HALF_W = 2.22      # window half width (stock, clip is 4.28 wide)
WIN_Z = {"1": (-6.93, -3.69), "5": (3.105, 6.345)}   # window z per flange mesh
WIN_R = (82.5, 90.5)   # radial band of the cut, scaled with K (drum 84.8..87.7)

NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
HERE = os.path.dirname(os.path.abspath(__file__))
OD_STOCK = 229.5   # flange diameter at SCALE
K = 1.0            # extra X/Y scale, set by --od
D = 0.0            # Z stretch per flange (and per core end), set by --width

# --width: every mesh has a band of plain drum wall (no vertices) where it is
# cut and its far end moved by D. z after SCALE, per mesh id: (split, side)
# side -1 moves the vertices below the split down, +1 the ones above it up.
SPLIT = {"1": [(0.0, -1)],              # plate on top, window at -6.9..-3.7
         "5": [(-3.0, +1)],             # plate below, window at 3.1..6.3
         "9": [(-10.0, -1), (10.0, +1)]}  # core: plain arms from 4.1 to 15.5


def scale(v, oid=None):
    v = v * np.array([SCALE * K, SCALE * K, SCALE])
    for z, side in SPLIT.get(oid, []) if D else []:
        sel = (v[:, 2] - z) * side > 0
        v[sel, 2] += side * D
    return v


def inner_width(xml):
    """Gap between the two flange plates, assembled (drum ends butt)."""
    out = 0.0
    for oid in FLANGES:
        v, _, _ = read_mesh(xml, oid)
        v = scale(v, oid)
        r = np.hypot(v[:, 0], v[:, 1])
        p = v[r > 92.0 * K, 2]
        if p.mean() > 0:     # plate on top: inner face down to drum end
            out += p.min() - v[:, 2].min()
        else:
            out += v[:, 2].max() - p.max()
    return out


def read_mesh(xml, oid):
    m = re.search(r'<object id="%s"[^>]*>\s*<mesh>(.*?)</mesh>' % oid, xml, re.S)
    body = m.group(1)
    v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float)
    f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), int)
    return v, f, m.span(1)


def mesh_xml(v, f):
    out = ["<mesh>\n    <vertices>\n"]
    out += ['     <vertex x="%.6g" y="%.6g" z="%.6g"/>\n' % tuple(p) for p in v]
    out.append("    </vertices>\n    <triangles>\n")
    out += ['     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(t) for t in f]
    out.append("    </triangles>\n   </mesh>")
    return "".join(out)


def to_manifold(v, f):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(v, np.float32),
                               tri_verts=np.asarray(f, np.uint32)))


def build(v, f):
    v = scale(v, CORE_MESH_ID)
    mesh = trimesh.Trimesh(v, f)
    # hub centre = centre of the round hole in the mid section
    sec = mesh.section([0, 0, 1], [0, 0, 0])
    loops = sorted(sec.discrete, key=lambda e: np.ptp(e[:, 0]))
    hole = loops[0][:, :2]
    A = np.c_[2 * hole, np.ones(len(hole))]
    cx, cy, _ = np.linalg.lstsq(A, (hole ** 2).sum(1), rcond=None)[0]
    z0, z1 = v[:, 2].min(), v[:, 2].max()
    h = z1 - z0
    seg = 256
    ring = (mf.Manifold.cylinder(h, BORE / 2 + WALL, BORE / 2 + WALL, seg)
            - mf.Manifold.cylinder(h + 2, BORE / 2, BORE / 2, seg).translate([0, 0, -1]))
    ring = ring.translate([cx, cy, z0])
    cut = mf.Manifold.cylinder(h + 2, BORE / 2 + WALL / 2, BORE / 2 + WALL / 2, seg) \
        .translate([cx, cy, z0 - 1])
    core = (to_manifold(v, f) - cut) + ring
    out = core.to_mesh()
    res = trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts)
    return res, (cx, cy)


def ring_of(shape_fn, n, r, z0):
    parts = []
    for i in range(n):
        a = 360.0 * i / n
        parts.append(shape_fn().rotate([0, 0, a + 30]).translate(
            [r * np.cos(np.radians(a)), r * np.sin(np.radians(a)), z0]))
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def build_flange(v, f, mid):
    v = scale(v, mid)
    r = np.hypot(v[:, 0], v[:, 1])
    fz = v[r > 92.0 * K, 2]          # flange plate z range (outside the drum)
    # pad 2 um so the fill never shares a face with the old lattice (coplanar
    # faces leave non-manifold edges)
    z0, z1 = fz.min() - 0.002, fz.max() + 0.002
    t = z1 - z0
    # outer edge pushed 0.37 mm into the rim: at some --od values it lands
    # exactly on the rim's inner wall and leaves non-manifold edges
    ro = FILL_R[1] * K + (0.37 if K != 1 else 0)
    fill = (mf.Manifold.cylinder(t, ro, ro, 512)
            - mf.Manifold.cylinder(t + 2, FILL_R[0] * K, FILL_R[0] * K, 512).translate([0, 0, -1])
            ).translate([0, 0, z0])
    part = to_manifold(v, f) + fill
    h = t + 2
    hole = lambda: mf.Manifold.cylinder(h, HOLE_D / 2, HOLE_D / 2, 24)
    hexa = lambda: mf.Manifold.cylinder(h, HEX_AF / np.sqrt(3), HEX_AF / np.sqrt(3), 6)
    n_hex = int(2 * np.pi * HEX_R * K / (HEX_AF / np.sqrt(3) * 2 + HEX_WEB))
    n_hole = int(round(HOLE_N * K))
    cuts = mf.Manifold.batch_boolean([
        ring_of(hole, n_hole, HOLE_R_IN * K, z0 - 1),
        ring_of(hole, n_hole, HOLE_R_OUT * K, z0 - 1).rotate([0, 0, 180.0 / n_hole]),
        ring_of(hexa, n_hex, HEX_R * K, z0 - 1)], mf.OpType.Add)
    if K != 1:
        wz0, wz1 = WIN_Z[mid][0] - 0.02, WIN_Z[mid][1] + 0.02   # off the old faces
        side = SPLIT[mid][0][1]
        wz0, wz1 = wz0 + side * D, wz1 + side * D
        r0, r1 = WIN_R[0] * K, WIN_R[1] * K
        box = mf.Manifold.cube([r1 - r0, 2 * WIN_HALF_W, wz1 - wz0]).translate([r0, -WIN_HALF_W, wz0])
        cuts = cuts + mf.Manifold.batch_boolean(
            [box.rotate([0, 0, a]) for a in (0, 90, 180, 270)], mf.OpType.Add)
    out = (part - cuts).to_mesh()
    return trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts), (z0, z1, n_hex)


def main(src, sfx=""):
    with zipfile.ZipFile(src) as z:
        xml = z.read("3D/3dmodel.model").decode("utf-8")
    print("inner width %.2f mm" % inner_width(xml))
    v, f, span = read_mesh(xml, CORE_MESH_ID)
    res, c = build(v, f)
    print("hub centre %.2f %.2f, watertight %s, bbox %s" %
          (c[0], c[1], res.is_watertight, np.round(res.extents, 2)))
    res.export(os.path.join(HERE, "spool_core_cc2%s.stl" % sfx))

    new = xml[:span[0] - len("<mesh>")] + mesh_xml(res.vertices, res.faces) + xml[span[1] + len("</mesh>"):]

    cv, cf, _ = read_mesh(xml, CLIP_MESH_ID)
    trimesh.Trimesh(cv * SCALE, cf).export(os.path.join(HERE, "spool_clip_cc2.stl"))
    print("clip: stock size, print 4")

    items = [CORE_ITEM_ID]
    for i, (mid, item) in enumerate(FLANGES.items(), 1):
        fv, ff, fspan = read_mesh(new, mid)
        fl, info = build_flange(fv, ff, mid)
        print("flange %d: plate z %.2f..%.2f, %d hexes, watertight %s, bbox %s" %
              (i, info[0], info[1], info[2], fl.is_watertight, np.round(fl.extents, 2)))
        fl.export(os.path.join(HERE, "spool_flange_%d_cc2%s.stl" % (i, sfx)))
        new = new[:fspan[0] - len("<mesh>")] + mesh_xml(fl.vertices, fl.faces) + new[fspan[1] + len("</mesh>"):]
        items.append(item)

    # build items: drop the 0.9 scale (meshes are already scaled), keep
    # orientation and position
    def fix(m):
        t = [float(x) for x in m.group(2).split()]
        t[:9] = [x / SCALE for x in t[:9]]
        return m.group(1) + " ".join("%.9g" % x for x in t) + m.group(3)
    for item in items:
        new = re.sub(r'(<item objectid="%s" transform=")([^"]+)(")' % item, fix, new)
    dst = os.path.splitext(src)[0] + "_cc2%s.3mf" % sfx
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            data = new.encode("utf-8") if it.filename == "3D/3dmodel.model" else zi.read(it)
            zo.writestr(it, data)
    print("wrote", dst)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--od", type=float, help="flange diameter in mm (default %.1f)" % OD_STOCK)
    ap.add_argument("--width", type=float, help="inner width between the flanges in mm (stock ~40)")
    a = ap.parse_args()
    if a.od:
        K = a.od / OD_STOCK
    if a.width:
        with zipfile.ZipFile(a.src) as z:
            D = (a.width - inner_width(z.read("3D/3dmodel.model").decode("utf-8"))) / 2
    main(a.src, ("_od%g" % a.od if a.od else "") + ("_w%g" % a.width if a.width else ""))
