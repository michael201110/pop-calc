# Main-board power routing and impedance review

This report records the earlier width-only revision. See the [current power and display review](../pcb-power-display-20261129/README.md) for the release files and revised figures.

Both front-assembly main boards now have wider 3.3 V supply traces from J3 and U4 to the JP3 source selector. The traces stay on the existing centerlines and reach 0.65 mm where clearance permits. Footprint, pad, drill, outline and stack geometry match the previous release. The assembler BOMs, placements and consignment lists are byte-identical.

| Copper path | Length | Prior drop at 1 A | Revised drop at 1 A |
|---|---:|---:|---:|
| J3 bench input to JP3 | 71.9 mm | 169 mV | 85–86 mV |
| U4 regulator output to JP3 | 156.0 mm | 312 mV | 165–171 mV |

These are DC estimates at 20 °C using nominal 35 µm outer copper. They exclude the shunt and connector contacts, ground return and distribution after JP3. At the assumed 1.753 A simultaneous peak, the revised U4 feed alone uses about 0.29–0.30 V of headroom. Capture both TP10 and TP13 through startup and a representative load step during first-article testing. [Path calculations](power-traces.json) · [Power qualification](../../docs/power-qualification.md)

C13 reaches U4 through 2.4 mm of copper. C14–C16 reach U4 through about 40–51 mm and contribute through that interconnect. The earlier output-bank capacitance estimate therefore needs a load-step and ripple test at U4. The TI PSpice macro stopped converging before regulation in ngspice with both a ramped input and a steady input with delayed enable. Startup remains a physical test. [TPS63070 output filter and layout guidance](https://www.ti.com/lit/ds/symlink/tps63070.pdf) · [Earlier capacitor calculation](../pcb-hardening-20261129/power-screen.json)

## Signal routing and order notes

A two-dimensional electrostatic model used 0.0889–0.0994 mm of outer prepreg, relative permittivity 4.05, a 40.64 µm plated trace cross section with a 17.78 µm base-to-top width difference, and a solder-mask relative permittivity of 3.8. These are inputs for screening the published 3313 construction. An ideal continuous ground plane under the pair isolates the effect of widths and gaps. [Model cases](impedance-screen.json) · [Published stackup](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html)

| Representative geometry | Artwork width and edge gap | Estimated differential impedance |
|---|---|---:|
| USB FS back trunk | 0.155 mm / 0.205 mm | 90–93 Ω |
| CSI coupled lengths | 0.120 mm / 0.205 mm | 102–104 Ω |
| DSI example with loose coupling | 0.120 mm / 0.680 mm | 110–114 Ω |

The DSI traces change layers at different positions and have long sections with loose or no same-layer coupling. The model describes the cross sections in the table. The complete path needs an assembled link test. Refilled copper has identical adjacent-ground coverage at the sampled USB, DSI, CSI and RF trace centers, using intervals of about 0.08 mm. Each layer entry in the layout data gives the routed length and the approximate length without adjacent ground, in millimetres. [Trace and reference-plane data](layout-screen.json)

Quote **1.00 mm four-layer FR-4, ENIG, 1 oz outer and 0.5 oz inner copper**, with JLC04101H-3313 or an equivalent symmetric construction. Confirm the actual laminate, finished copper and dielectric thickness before approving artwork. Request 90 Ω differential USB FS, 100 Ω differential MIPI and 50 Ω single-ended RF, including the offered tolerance and impedance test coupon options. Ask for review against the actual DSI fanout and return paths and approve any proposed artwork adjustments. Supply the IPC-D-356 file for bare-board electrical test. [Fabricator’s impedance calculator guide](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator) · [Espressif layout targets](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html)

## Release checks

- KiCad 10.0.5 reports zero DRC violations, unconnected items, schematic parity findings and ERC findings for both nominal main boards.
- Both boards show zero opens or copper shorts when all traces are reduced to 75% or increased to 120%, with via, pad and fill geometry held nominal. Those deliberately altered copies produce nominal rule findings and serve as sensitivity checks.
- The new front-only packages have 236 thin and 231 Rev1 SMT placements. Electrical test coordinates and drill features match the previous release. [Thin checks](../../fabrication/thin-main-first-article/check/manufacturability.json) · [Rev1 checks](../../fabrication/rev1-20261129-single-sided/main/check/manufacturability.json)
- The fabricator’s stackup and preview, measured rail response and the working display interconnect remain first-article gates. Use the open-bench Rev1 and rigid Focus adapter to bring up the PCB and display without depending on the handheld flexes. [Home bring-up guide](../../../docs/home-build.md)

[Thin package](../../fabrication/thin-main-first-article/README.md) · [Rev1 package](../../fabrication/rev1-20261129-single-sided/RELEASE.md)
