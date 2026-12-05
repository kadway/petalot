#!/usr/bin/env python3
"""Convert a Bambu Studio / OrcaSlicer .3mf into one binary STL per part.

    python hardware/tools/3mf_to_stl.py <file.3mf> [output_dir]

Each part keeps its transform inside its object, so the parts of an assembly
stay in place relative to each other. Objects are not moved to their
build-plate position. Output files are named after the object and part names
stored in the 3MF (Metadata/model_settings.config). Standard library only.
"""
import os
import re
import struct
import sys
import zipfile
import xml.etree.ElementTree as ET

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
IDENTITY = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]


def parse_transform(s):
    # 3MF order: m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32 (row vectors)
    return [float(v) for v in s.split()] if s else IDENTITY


def compose(a, b):
    """Return the transform that applies a, then b."""
    out = []
    for r in range(3):
        for c in range(3):
            out.append(sum(a[r * 3 + k] * b[k * 3 + c] for k in range(3)))
    for c in range(3):
        out.append(sum(a[9 + k] * b[k * 3 + c] for k in range(3)) + b[9 + c])
    return out


def apply(m, x, y, z):
    return (x * m[0] + y * m[3] + z * m[6] + m[9],
            x * m[1] + y * m[4] + z * m[7] + m[10],
            x * m[2] + y * m[5] + z * m[8] + m[11])


def safe_name(s):
    s = re.sub(r"\.stl$", "", s, flags=re.I).strip()
    return re.sub(r'[<>:"/\\|?*]+', "_", s) or "part"


class Package:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.models = {}

    def model(self, path):
        path = path.lstrip("/")
        if path not in self.models:
            root = ET.fromstring(self.zip.read(path))
            self.models[path] = {o.get("id"): o for o in root.iter(CORE + "object")}
        return self.models[path]

    def triangles(self, path, obj_id, m, out):
        obj = self.model(path)[obj_id]
        mesh = obj.find(CORE + "mesh")
        if mesh is not None:
            verts = [apply(m, float(v.get("x")), float(v.get("y")), float(v.get("z")))
                     for v in mesh.iter(CORE + "vertex")]
            for t in mesh.iter(CORE + "triangle"):
                out.append((verts[int(t.get("v1"))], verts[int(t.get("v2"))], verts[int(t.get("v3"))]))
        comps = obj.find(CORE + "components")
        if comps is not None:
            for c in comps.findall(CORE + "component"):
                sub = c.get(PROD + "path") or path
                self.triangles(sub, c.get("objectid"), compose(parse_transform(c.get("transform")), m), out)


def write_stl(path, tris):
    with open(path, "wb") as f:
        f.write(b"3mf_to_stl".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            ln = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** 0.5 or 1.0
            f.write(struct.pack("<12fH", n[0] / ln, n[1] / ln, n[2] / ln, *a, *b, *c, 0))


def names_from_config(pkg):
    """{object id: (object name, [part names in order])} from Bambu/Orca metadata."""
    try:
        root = ET.fromstring(pkg.zip.read("Metadata/model_settings.config"))
    except KeyError:
        return {}
    names = {}
    for o in root.findall("object"):
        oname = next((m.get("value") for m in o.findall("metadata") if m.get("key") == "name"), None)
        parts = []
        for p in o.findall("part"):
            parts.append(next((m.get("value") for m in p.findall("metadata") if m.get("key") == "name"), None))
        names[o.get("id")] = (oname, parts)
    return names


def convert(src, out_dir):
    pkg = Package(src)
    os.makedirs(out_dir, exist_ok=True)
    names = names_from_config(pkg)
    main = "3D/3dmodel.model"
    root = ET.fromstring(pkg.zip.read(main))
    build_ids = [i.get("objectid") for i in root.iter(CORE + "item")]
    used = set()
    written = 0
    for oid in build_ids:
        obj = pkg.model(main)[oid]
        oname, part_names = names.get(oid, (None, []))
        oname = safe_name(oname or obj.get("name") or "object_" + oid)
        comps = obj.find(CORE + "components")
        jobs = []
        if comps is not None and len(comps) > 1:
            for i, c in enumerate(comps.findall(CORE + "component")):
                pname = part_names[i] if i < len(part_names) and part_names[i] else "part%d" % (i + 1)
                jobs.append(("%s - %s" % (oname, safe_name(pname)), [c]))
        else:
            jobs.append((oname, None))
        for name, only in jobs:
            tris = []
            if only is None:
                pkg.triangles(main, oid, IDENTITY, tris)
            else:
                c = only[0]
                pkg.triangles(c.get(PROD + "path") or main, c.get("objectid"),
                              parse_transform(c.get("transform")), tris)
            base, n = name, 2
            while name.lower() in used:
                name = "%s (%d)" % (base, n)
                n += 1
            used.add(name.lower())
            write_stl(os.path.join(out_dir, name + ".stl"), tris)
            written += 1
            print("  %-55s %7d triangles" % (name + ".stl", len(tris)))
    print("%d STL files in %s" % (written, out_dir))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + "_stl"
    convert(src, out)
