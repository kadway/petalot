# Heater gate driver (two NPN)

Drives the heater MOSFET with a 12 V gate from the NodeMCU's 3.3 V D0. Use it
when the MOSFET is not truly logic-level: an IRFZ44N, or a fake "IRLZ44N" that
only switches 3 A with 5 V or more on the gate.

![schematic](heater_driver.png)

- **Same logic as the stock board.** D0 HIGH turns the heater on, so the
  firmware needs no change.
- **Safe at boot.** GPIO16 floats while the ESP starts. R2 holds Q1 off, so Q2
  holds the gate at 0 V.
- **Parts.** Q1 and Q2 can be any general-purpose NPN: BC547 (front view
  C-B-E) or 2N2222 (E-B-C). TO-92 pinouts vary, so check yours with a
  multimeter. All resistors are 1/4 W; R5 dissipates about 0.14 W while the
  heater is off.
- **Ground.** Every ground in the schematic is the same node: PSU −, NodeMCU
  GND, the Q1 and Q2 emitters, and the MOSFET source.

A genuine logic-level MOSFET (IRLB8721, IRLZ44N or IRL540N, bought from a
proper distributor) driven straight from D0 does the same job without this
circuit.

Regenerate the image: `python heater_driver.py` (needs `schemdraw`).
