"""Go/no-go gauge for PETALOT filament: pull the filament through a hole
before loading it, so thick spots stop here and not in the extruder.

    python hardware/filament_gauge/filament_gauge.py

Writes filament_gauge.step (CAD) and filament_gauge.stl / .3mf (slicer)
next to this script. Every size is a constant below, in mm.

Holes are vertical in print orientation, so they come out round. Each one
has a short straight land in the middle and a cone on both sides, so the
filament slides in from either side without scraping. The nominal size is
engraved next to each hole.
"""
import os
import numpy as np
import pyparsing
if not hasattr(pyparsing, "DelimitedList"):     # pyparsing < 3.1, CadQuery needs it
    pyparsing.DelimitedList = pyparsing.delimited_list
import cadquery as cq
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))

HOLES = [1.80, 1.85, 1.90, 1.95, 2.00]   # nominal diameters
PITCH = 12.0          # hole spacing
BODY_W = 22.0         # depth of the plate (Y)
BODY_T = 6.0          # thickness (Z, print height)
LAND = 2.0            # straight part of each hole
CONE_D = 6.0          # cone mouth diameter on both faces
TEXT_SIZE = 3.6
TEXT_DEPTH = 0.6
MOUNT_D = 4.2         # hole to screw or zip-tie it near the extruder entry
CORNER = 2.0


def gauge():
    n = len(HOLES)
    length = PITCH * (n + 1) + 8
    x0 = -length / 2 + PITCH                      # first filament hole
    body = (cq.Workplane("XY").box(length, BODY_W, BODY_T, centered=(True, True, False))
            .edges("|Z").fillet(CORNER).faces(">Z").edges().chamfer(0.6)
            .faces("<Z").edges().chamfer(0.4))
    cone_h = (BODY_T - LAND) / 2
    yh = 3.0                                      # holes toward +Y, text below
    for i, d in enumerate(HOLES):
        x = x0 + i * PITCH
        land = cq.Workplane("XY").center(x, yh).circle(d / 2).extrude(BODY_T)
        lower = cq.Solid.makeCone(CONE_D / 2, d / 2, cone_h, cq.Vector(x, yh, 0))
        upper = cq.Solid.makeCone(d / 2, CONE_D / 2, cone_h,
                                  cq.Vector(x, yh, BODY_T - cone_h))
        body = body.cut(land).cut(cq.Workplane().add(lower)).cut(cq.Workplane().add(upper))
        label = (cq.Workplane("XY").workplane(offset=BODY_T)
                 .center(x, yh - 7.0)
                 .text("%.2f" % d, TEXT_SIZE, -TEXT_DEPTH, kind="bold",
                       halign="center", valign="center"))
        body = body.cut(label)
    # mount hole at the free end
    xm = x0 + n * PITCH + 2
    body = body.cut(cq.Workplane("XY").center(xm, 0).circle(MOUNT_D / 2).extrude(BODY_T))
    return body, length


def write_3mf(path, name, m):
    import zipfile
    v = "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(p) for p in m.vertices)
    t = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces)
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'
             '<object id="1" name="%s" type="model"><mesh><vertices>%s</vertices>'
             '<triangles>%s</triangles></mesh></object></resources><build>'
             '<item objectid="1" transform="1 0 0 0 1 0 0 0 1 128 128 0"/></build></model>'
             % (name, v, t))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
                   'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)


def main():
    g, length = gauge()
    cq.exporters.export(g, os.path.join(HERE, "filament_gauge.step"))
    cq.exporters.export(g, os.path.join(HERE, "filament_gauge.stl"),
                        tolerance=0.02, angularTolerance=0.1)
    v, f = g.val().tessellate(0.02, 0.1)
    m = trimesh.Trimesh([(p.x, p.y, p.z) for p in v], f)
    m.merge_vertices()
    write_3mf(os.path.join(HERE, "filament_gauge.3mf"), "filament_gauge", m)
    print("valid %s, watertight %s, %s mm, holes %s" %
          (g.val().isValid(), m.is_watertight, np.round(m.extents, 1), HOLES))


if __name__ == "__main__":
    main()
