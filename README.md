# pop!calc

A pocket scientific calculator with 49 physical keys, a Focus LCD, USB-C and a printable enclosure. The calculator and graphing interface run in a desktop preview. The electronics are at the first-article stage and have not been signed off as an assembled handheld.

[Run the calculator preview](firmware/README.md) · [First-article checklist](docs/first-article-release.md) · [Engineering handoff](docs/AI_HANDOFF.md)

## Choose the right build

| Path | Start here |
| --- | --- |
| Try the software first | [Windows and Linux preview quickstart](firmware/README.md). No ESP32-P4 or ESP-IDF required. |
| Quote the **current Rev1 open-bench unit** | [Rev1 fabrication and assembly package](hardware/fabrication/rev1-20261129-single-sided/RELEASE.md), with the rigid Focus adapter and straight bench cable. [Bench fixtures](hardware/mechanical/home-bench/README.md) · [Home bring-up guide](docs/home-build.md). |
| Explore the **archived V7 slim handheld** | [Mechanical revisions](hardware/mechanical/README.md) and [V7 fit/print kit](hardware/mechanical/print-v7-exam/README.md). The slim enclosure uses the archived thin PCB and its own display flex, not the current Rev1 bench setup. |

![CAD render of the archived V7 slim handheld, not the Rev1 bench unit](hardware/mechanical/print-v7-exam/finished-assembly.png)

*V7 slim design render. This is a fit reference, not a photo of an assembled unit.*

The first hardware milestone is a bench-powered Rev1 with a working display and all 49 keys. Camera, speaker and portable power each have separate bring-up or qualification steps. Do not treat workstation checks as physical verification.

## Repository map

- [Firmware, preview and tests](firmware/README.md)
- [Hardware sources, adapters and fabrication archive](hardware/README.md)
- [KiCad project](hardware/popcalc.kicad_pro) and [source history](docs/kicad-history.md)
- [Development checks](CONTRIBUTING.md) and [copy provenance](COPY_MANIFEST.md)

The `audit-baseline-20261128` tag records the audited starting point.
