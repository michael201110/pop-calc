> Current9 November2026: four-layer unified Rev1 approved and implemented (archive reference `four-layer-conversion.md`). **Four layers are FINAL unless the designer explicitly revisits them.** Nominal1.0mm JLCPCB 4-layer JLC3313 class; factory stack/impedance unqualified. No placement,routing,vias,zones,outline,schematic or DRC-rule changes. Designer owns placement/routing/Fusion. Older two-layer/split-board statements below are historical. DESIGN IN PROGRESS; charging disabled.

# Phase 7 board architecture

**ENGINEERING PREVIEW — NOT RELEASED FOR MANUFACTURE.** Phase 6 assessment permits conditional board candidates, not final routing. See Phase 6 summary (archive reference `phase6-summary.md`).

| Arrangement | Thickness and integration | Cost / routing / assembly | Service and reliability |
| --- | --- | --- | --- |
| Single rigid board | One plane cannot serve main electronics at Z6.6 and floating key contacts at Z3.0 without a new mechanical arrangement | Lowest connector count, but large cutouts and wasted area; signal escape competes with battery and seating motion | Board removal disturbs all assemblies; does not preserve the current floating-carrier model |
| Separate rigid main and keyboard | Preserves existing planes, recess stroke and battery rear space | Two board types plus connectors; keypad density modest, high-speed local to main | Replaceable keyboard; interconnect must tolerate seating and removal |
| Rigid boards with FFC/harness | Adds small USB and service boards at established rear planes; connector heights already allocated | Four small board types, more assembly and harness work; USB/camera flexes must be separately qualified | Preferred conditional architecture: conventional rigid boards, detachable interconnects; cable strain and contact orientation remain gates |
| Rigid-flex | Could eliminate some connectors but fixed stack/flex bend zones must accommodate multiple moving planes | Highest one-off tooling and specialist assembly cost; dynamic flex qualification essential | Fewer connectors, expensive rework; no demonstrated benefit justifies selecting it now |

Select **four rigid candidate boards**, with detachable FFC/harnesses still unselected. Main↔keyboard uses 14 matrix nets plus two ground positions in a candidate 16-way interconnect; neither final mating direction nor pin numbering is assigned. USB requires a separately qualified controlled pair and power/ground interconnect; service requires reviewed reset/boot/OFF harness routing. Do not route USB over an arbitrary general-purpose FFC. Camera/display require their own documented interfaces. No board-to-board connectivity is fabricated in the native files.

## Coordinate contract and outlines

Device origin is top-left of the front face. KiCad X=device X, Y=device Y in mm; no scale or visual tracing. Device Z increases toward the rear. Front copper faces decreasing device Z; back copper faces increasing Z. The unified board is four copper layers on the JLCPCB 1.0 mm JLC3313 stack. The 1.6 mm and six-layer statements in this historical section are superseded. Native outlines are generated from CAD parameters, reopened, and compared by solid symmetric difference against the original CAD solids.

| Board | XY bounding rectangle, mm | Device Z, mm | Shape / file |
| --- | --- | --- | --- |
| Main | X5–90, Y14–63 | 6.6–8.2 | Camera/display-flex/keyboard-flex edge notches; `hardware/popcalc.kicad_pcb` |
| Keyboard | X5–90, Y64–170 | 3.0–4.6 | Top-right notch ends Y68.2; `hardware/pcb/popcalc-keyboard.kicad_pcb` |
| USB | X30–66, Y163–177.5 | 10.0–11.6 | `hardware/pcb/popcalc-usb.kicad_pcb` |
| Service | X68–81, Y166–176 | 10.8–12.4 | `hardware/pcb/popcalc-service.kicad_pcb` |

Main vertex chain: (5,14),(49,14),(49,31),(77,31),(77,44.5),(90,44.5),(90,56),(77,56),(77,63),(5,63). Keyboard: (5,64),(78,64),(78,68.2),(90,68.2),(90,170),(5,170). This is a candidate, not a frozen machining drawing. Neither mounting holes nor locating pins have been invented: Phase 5 carriers/rails reserve their support, but exact retention/fastener tolerances must be designed before fabrication.

## Placement and mechanical restrictions

Module U1 is on main rear, centre (20.5,43.5), native left-right flip applied with KiCad, 25mm body X8–33/Y31–56. Its pad/courtyard extent is larger than its body. Manufacturer nominal height plus assumed solder/tolerance gives Z8.3–11.8 and 0.6mm to the pan at Z12.4. No 3D STEP transform has been guessed. The vendor pad2 RF port is reserved for a qualified antenna system; the 27mm courtyard is not an antenna keepout.

The power allocation X36–53/Y37–58/Z8.2–10.5 is a volume only. The display mate X71.4–77/Y28.5–42.6/Z8.2–10.2 and keyboard mate X77.7–89.8/Y50–55.6/Z8.2–10.2 remain graphic reservations, without pads. Storage/debug locations are deferred until their packages, access and routing are known. Test pads TP9–13 are on main rear at Y61/X39,44,49,54,59; handheld probe access requires cartridge withdrawal. They are not a bed-of-nails fixture design.

49 diode candidate footprints occupy the approved Phase 5 offsets on keyboard front, rotated 90 degrees. All 49 key centres/circles are non-copper mechanical graphics; switches have no invented lands. Native diode graphic/courtyard bounding boxes are used conservatively in the CAD check, with assumed Z1.6–3.0. Exact diode height/part approval and switch terminal pairing remain release gates. No rear keyboard components are allowed in the pack swelling/insulation volume X17–69/Y88–160/Z6.3–12.7. Component restrictions are three-dimensional; a blanket all-layer XY battery ban would incorrectly exclude the existing front-side key circuitry.

Camera notch and slider/guide/flex reservations remain free of placed circuitry. USB body X42.5–52.5/Y169.5–178/Z6.5–10 must align with the bottom cap opening; connector/harness access is not established by this empty candidate board. Service switches remain unplaced. End-cap screws, cartridge rails, display seating and cable loop volumes are carried through the CAD integration. RF allocation X7–29/Y174–178/Z3–8 is only an antenna design volume, not a certified keepout or metal-enclosure solution.
