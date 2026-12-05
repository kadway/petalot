"""Strip sensor do PETALOT adaptado a um micro switch de 20 mm (tipo KW11 com rolete).

Mantem do original:
  - o topo (janela do rolete + ranhuras onde a tampa "strip sensor cap" encaixa),
    subido RAISE mm;
  - a orelha redonda com o furo do parafuso, a mesma altura (assenta na madeira).
Novo: o corpo, com bolso para o switch, rasgos de afinacao e saida dos fios.

Eixos do STL original: X ao longo da tira, Y largura, Z para cima (base em z=-8.36).
Correr: python strip_sensor_20mm.py   (manifold3d, trimesh, numpy)
"""
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(HERE, "strip_sensor_original.stl")

# ---- Switch medido (mm) -----------------------------------------------------------
SW_L, SW_H, SW_T = 20.0, 10.3, 6.4   # comprimento, altura (sem terminais), espessura
HOLE_D = 2.5                         # furos do switch
HOLE_SPACING = 9.75                  # entre centros (medido 10, fotografia ~9.5: os rasgos aceitam os dois)
HOLE_FROM_TERM = 2.9                 # do centro dos furos a aresta dos terminais (fotografia)
ROLLER_TOP = 20.0                    # da aresta dos terminais ao topo do rolete (repouso)
TERM_L = 4.0                         # terminais
ROLLER_R = 2.35
ROLLER_X = 1.3                       # centro do rolete a partir da ponta do corpo

# ---- Desenho -------------------------------------------------------------------------
Z0 = -8.36            # base do original (assenta na madeira)
TOP0 = 8.36           # topo do original
CUT = 3.0             # o topo original acima desta cota e reaproveitado
RAISE = 7.0           # quanto sobe o topo (e a tira)
HALF_W = 6.18         # meia largura do original
CLR = 0.2             # folga a volta do switch
ROLLER_ABOVE = 2.0    # rolete em repouso sobressai 2 mm do topo (para dentro do canal da tampa)
SLOT = 1.5            # afinacao +-1.5 mm na altura
SLOT_W = 3.2          # largura do rasgo (aceita 9.3-10.7 mm entre furos com M2.5)
WALL_END = 1.6
X_BODY0 = 0.0         # ponta do switch do lado do rolete (por baixo da janela -2.6..4.5)

TOP = TOP0 + RAISE
Z_TERM = TOP + ROLLER_ABOVE - ROLLER_TOP      # aresta dos terminais
Z_ACT = Z_TERM + SW_H                          # face de cima do switch
Z_HOLE = Z_TERM + HOLE_FROM_TERM
X_END = X_BODY0 + SW_L + CLR + WALL_END        # nova ponta direita
EXT_TOP = 13.8                                 # altura da extensao (abaixo da tira)


def load_orig():
    tm = trimesh.load(ORIG)
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                         tri_verts=np.asarray(tm.faces, np.uint32)))


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def prism_xz(pts, y0, y1):
    """Poligono no plano XZ extrudido entre y0 e y1."""
    cs = CrossSection([[(x, z) for x, z in pts]])
    # extrude em Z, depois rodar para que o eixo de extrusao seja Y
    m = cs.extrude(y1 - y0).rotate([90, 0, 0])   # (x, y', e) -> (x, -e, y')
    return m.translate([0, y1, 0])


def build():
    orig = load_orig()
    top = (orig ^ box(-20, -20, CUT, 30, 20, 20)).translate([0, 0, RAISE])
    ear = orig ^ box(-20, -20, -20, -5.45, 20, 20)

    # corpo novo: do lado esquerdo cola a orelha, a direita cresce ate X_END
    body = box(-5.5, -HALF_W, Z0, 15.0, HALF_W, CUT + RAISE + 0.05)
    r = 1.0  # cantos arredondados na ponta direita
    ext_cs = CrossSection.square([X_END - 15.0 - 2 * r, 2 * HALF_W - 2 * r]).translate([15.0 + r, -HALF_W + r])
    ext_cs = ext_cs.offset(r, JoinType.Round, 2.0, 32)
    ext = ext_cs.extrude(EXT_TOP - Z0).translate([0, 0, Z0])
    part = body + ext + box(15.0, -HALF_W, Z0, 16.5, HALF_W, EXT_TOP) + top + ear  # lado esquerdo da extensao sem arredondar

    # bolso do switch + espaco para a alavanca (ate debaixo da janela)
    y = SW_T / 2 + CLR
    xr = X_BODY0 + SW_L + CLR
    cav = prism_xz([(X_BODY0 - 0.4, Z0 - 2), (xr, Z0 - 2), (xr, Z_ACT + 2.8 + SLOT),
                    (4.5, TOP), (X_BODY0 - 0.4, TOP)], -y, y)
    part = part - cav

    # saida dos fios (lado +Y, por baixo dos terminais)
    part = part - box(X_BODY0 + 1.0, 0, Z0 - 1, X_BODY0 + SW_L - 1.0, HALF_W + 1, Z_TERM - 1.2)

    # rasgos verticais para os parafusos M2.5, nas duas paredes
    cx = X_BODY0 + SW_L / 2
    for x in (cx - HOLE_SPACING / 2, cx + HOLE_SPACING / 2):
        cs = CrossSection.square([SLOT_W, 2 * SLOT], True).translate([x, Z_HOLE])
        cs = cs + CrossSection.circle(SLOT_W / 2, 32).translate([x, Z_HOLE - SLOT]) \
                + CrossSection.circle(SLOT_W / 2, 32).translate([x, Z_HOLE + SLOT])
        slot = cs.hull().extrude(2 * HALF_W + 4).rotate([90, 0, 0]).translate([0, HALF_W + 2, 0])
        part = part - slot
    return part


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)


def main():
    part = build()
    tm = to_trimesh(part)
    out = os.path.join(HERE, "strip_sensor_20mm.stl")
    tm.export(out)
    print("strip_sensor_20mm.stl  %.1f x %.1f x %.1f mm  watertight=%s  vol=%.2f cm3"
          % (*tm.extents, tm.is_watertight, tm.volume / 1000))
    print("topo z=%.2f (era %.2f), terminais %.2f..%.2f (base %.2f), face switch %.2f, furos z=%.2f, rolete topo %.2f"
          % (TOP, TOP0, Z_TERM - TERM_L, Z_TERM, Z0, Z_ACT, Z_HOLE, TOP + ROLLER_ABOVE))


if __name__ == "__main__":
    main()
