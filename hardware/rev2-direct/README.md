# Rev2 Direct: active calculator main board

**Engineering checkpoint only. Do not fabricate or order.** This is the only active calculator main PCB. Open [popcalc.kicad_pro](popcalc.kicad_pro) in KiCad 10. It uses four copper layers, front-side assembly and the direct Focus display connection. It is not a drop-in replacement for the Rev1 bench or V7 thin builds.

The board is the verified 5 December 2026 clock-reference checkpoint, SHA-256 `832fc58d7482aa053cf3965472887625b6fc9eb415400266dac19c807f57ea44`. The local In1 ground fill closes the previously measured 3.075 mm display-clock P gap without changing the signal routing, components, or outline. [Ground-fill evidence](clock-reference-verification.json) KiCad 10.0.5 reported zero DRC errors, unconnected items, schematic-parity findings or ERC findings, with 28 dangling-copper warnings. All six camera/display pairs meet the length limits. [DRC report](native-drc.json) · [ERC report](native-erc.json)

The copper-layer map has filled GND pours on F.Cu, In1.Cu and B.Cu. In2.Cu remains the +3V3 power layer, with its existing local GND return patches retained. Pours are present on those three layers; this does not mean their reference copper is uninterrupted along every signal.

Release gates:

- Close the remaining high-speed ground-reference gaps and confirm impedance for the exact four-layer manufacturer stack. The next longest measured break on display-clock P is 1.555 mm elsewhere; other high-speed reference and impedance checks are still open. [Gap measurements](contiguous-return-gaps.json)
- Confirm the lower J60 connector, retention and moving camera flex fit through the full travel in the closed case; complete physical and electrical first-article checks.
- Approve assembly parts, footprint warnings and the USB-C shell solder process before producing fabrication and assembly files.

[Archived main boards](../archive/README.md) · [Hardware index](../README.md)
