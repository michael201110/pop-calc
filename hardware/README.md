# pop!calc hardware

Open **Rev1** for calculator board work. It uses four copper layers and front-side assembly. Quote the 231-placement package for the first assembled board. [Rev1 KiCad project](popcalc.kicad_pro) · [Fabrication and assembly package](fabrication/rev1-20261129-single-sided/RELEASE.md) · [First-unit PCB review and U2 via treatment](validation/first-unit-pcb-review-20261129/README.md)

| Supporting part | Source and documentation |
|---|---|
| Rigid Focus display adapter | [KiCad project](focus-display-adapter/popcalc-focus-adapter.kicad_pro) · [Panel pinout and adapter fabrication](focus-display-adapter/README.md) |
| Straight Focus host cable | [KiCad project](focus-bench-cable/popcalc-focus-bench-cable.kicad_pro) · [50 mm cable and supplier notes](focus-bench-cable/README.md) |
| Seltech speaker contact carrier | [KiCad project](speaker-contact-carrier/popcalc-speaker-carrier.kicad_pro) · [Carrier fabrication and wiring](speaker-contact-carrier/README.md) |
| Passive Focus flex for the slim handheld | [KiCad project](display-flex-thin/routing/popcalc-slim-focus.kicad_pro) · [Slim flex supplier notes](display-flex-thin/README.md) |

Start with the electrical checkout and bench fixtures. Portable power has a separate test sequence. [First-article guide](../docs/first-article-release.md) · [Bench bring-up](../docs/home-build.md) · [Bench fixtures](mechanical/home-bench/README.md) · [Battery qualification](docs/slim-portable-power.md)

The V7 enclosure and top-bar LED use the archived thin board layout. The checkpoint also contains the older KiCad designs and prototypes. [KiCad source history](../docs/kicad-history.md) · [V7 Fusion assembly](mechanical/fusion360/V7/README.md) · [Neptune 4 print files](mechanical/print-v7-exam/README.md) · [Engineering handoff](../docs/AI_HANDOFF.md)
