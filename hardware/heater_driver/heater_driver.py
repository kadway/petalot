"""Draws the two-NPN gate driver for the heater MOSFET (heater_driver.png).

D0 HIGH -> heater ON, same logic as the stock board, so no firmware change.
Run: python heater_driver.py   (needs schemdraw, matplotlib)
"""
import os
import schemdraw
import schemdraw.elements as elm

HERE = os.path.dirname(os.path.abspath(__file__))


def vlabel(d, el, text, dx=0.35):
    """Label a vertical element on its right side, centred."""
    x = max(el.start[0], el.end[0]) + dx
    y = (el.start[1] + el.end[1]) / 2
    d += elm.Label().at((x, y)).label(text, "right", halign="left")


with schemdraw.Drawing(file=os.path.join(HERE, "heater_driver.png"), show=False, dpi=150) as d:
    d.config(fontsize=12, unit=2.5)

    # --- input: D0 -> R1 -> Q1 base, R2 pull-down ---------------------
    d += elm.Dot(open=True).at((0, 0)).label("D0 (NodeMCU)", "left")
    d += elm.Resistor().right().label("R1  1k")
    d += (nb1 := elm.Dot())
    d += elm.Line().right().length(0.75)
    d += (q1 := elm.BjtNpn(circle=True).anchor("base"))
    d += elm.Label().at((q1.base[0] + 1.0, q1.base[1] - 1.1)).label("Q1 NPN", "right", halign="left")
    d += (r2 := elm.Resistor().at(nb1.center).down())
    vlabel(d, r2, "R2\n10k")
    d += elm.Ground()
    d += elm.Line().at(q1.emitter).down().toy(r2.end)
    d += elm.Ground()

    # --- Q1 collector: R3 to +12 V, R4 to Q2 base ---------------------
    d += (nc1 := elm.Dot().at(q1.collector))
    d += elm.Line().up().length(0.5)
    d += (r3 := elm.Resistor().up())
    vlabel(d, r3, "R3\n10k")
    d += elm.Vdd().label("+12V")
    d += elm.Line().at(nc1.center).right().length(0.8)
    d += elm.Resistor().right().label("R4  10k")
    d += (q2 := elm.BjtNpn(circle=True).anchor("base"))
    d += elm.Label().at((q2.base[0] + 1.0, q2.base[1] - 1.1)).label("Q2 NPN", "right", halign="left")
    d += elm.Line().at(q2.emitter).down().toy(r2.end)
    d += elm.Ground()

    # --- Q2 collector = gate node: R5 pull-up to +12 V ----------------
    d += (nc2 := elm.Dot().at(q2.collector))
    d += elm.Line().up().length(0.5)
    d += (r5 := elm.Resistor().up())
    vlabel(d, r5, "R5\n1k")
    d += elm.Vdd().label("+12V")

    # --- MOSFET: gate left, drain up, source down ---------------------
    d += elm.Line().at(nc2.center).right().length(2.2)
    d += (m := elm.NFet(bulk=False).reverse().anchor("gate"))
    d += elm.Label().at((m.drain[0] + 0.5, m.gate[1])).label(
        "IRFZ44N\nfrente: G – D – S", "right", halign="left")
    d += elm.Label().at((m.gate[0] - 0.1, m.gate[1] + 0.35)).label("G", "left", fontsize=10)
    d += elm.Label().at((m.drain[0] + 0.2, m.drain[1] + 0.3)).label("D", "right", fontsize=10)
    d += elm.Label().at((m.source[0] + 0.2, m.source[1] - 0.3)).label("S", "right", fontsize=10)
    d += elm.Line().at(m.source).down().toy(r2.end)
    d += elm.Ground()
    d += elm.Line().at(m.drain).up().length(0.5)
    d += (rh := elm.Heater() if hasattr(elm, "Heater") else elm.Resistor())
    rh.up()
    vlabel(d, rh, "Cartucho\n12 V, ~4 Ω")
    d += elm.Vdd().label("+12V")

    d += elm.Label().at((-3.0, r2.end[1] - 2.2)).label(
        "D0 HIGH  →  Q1 ON  →  Q2 OFF  →  gate a 12 V (por R5)  →  aquece\n"
        "D0 LOW, ou a flutuar no arranque (R2 segura Q1 OFF)  →  Q2 ON  →  gate a 0 V  →  desligado\n"
        "Massas todas comuns: fonte −, GND do NodeMCU, emissores de Q1/Q2, source.\n"
        "Resistências de 1/4 W.  Q1/Q2: qualquer NPN de uso geral (BC547, 2N2222…).",
        "right", halign="left", fontsize=10)
