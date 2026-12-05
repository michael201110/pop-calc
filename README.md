# pop!calc

A pocket scientific calculator with 49 physical keys, a centered Focus LCD, USB-C, and a printable wraparound enclosure. The calculator software already runs in a desktop preview. The physical electronics are at the first-article stage.

![Slim pop!calc CAD preview](hardware/mechanical/print-v7-exam/finished-assembly.png)

[Active Rev2 Direct development board](hardware/rev2-direct/README.md) · [Archived Rev1 bench build guide](docs/first-article-release.md)

## Build at home

| Start with | What you can do |
|---|---|
| [Run the calculator](firmware/README.md) | Use the calculator and graphing interface through the desktop preview. |
| [Print the fit samples](hardware/mechanical/print-v7-exam/README.md) | Try the circular keys, recessed TPU collars and actuator lengths on a Neptune 4 with a 0.2 mm nozzle. |
| [Build the electronics on an open bench](docs/home-build.md) | Quote the front-side Rev1 main PCB and rigid Focus adapter for professional SMT assembly. Handle the print, mechanical assembly and first-article checks at home. |
| [Explore the slim handheld](hardware/mechanical/README.md) | Open the 3D viewer and the 14.52 mm enclosure print files. The slim build uses the archived thin main board and its custom flexes. |

The first hardware milestone is a bench-powered calculator with working keys and display. Use the staged Focus firmware and a verified cable on the bench. The handheld adds the matching enclosure and portable power. The camera and speaker have separate test images for electrical bring-up before mechanical integration.

## Project files

- [Active Rev2 Direct KiCad project](hardware/rev2-direct/README.md) · [Archived boards and historical releases](hardware/archive/README.md)
- [Focus LCD and adapter](hardware/focus-display-adapter/README.md) · [Speaker carrier](hardware/speaker-contact-carrier/README.md)
- [Printable bench fixtures](hardware/mechanical/home-bench/README.md) · [Bench print ZIP](hardware/mechanical/popcalc-home-bench-neptune4.zip) · [Mechanical revisions and compatibility](hardware/mechanical/README.md)
- [First-article build guide](docs/home-build.md) · [Engineering handoff](docs/AI_HANDOFF.md)

The Git tag audit-baseline-20261128 identifies the audited starting point. [Copy provenance](COPY_MANIFEST.md)
