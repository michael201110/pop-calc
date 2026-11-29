# pop!calc hardware

Both current main boards use front-side assembly and four copper layers. Pick the board and display interconnect together.

| Build | Board and fabrication files | Display and mechanical parts |
|---|---|---|
| Slim handheld | [Thin main KiCad project](validation/thin-redesign/pcb/popcalc.kicad_pro) · [236-placement first-article package](fabrication/thin-main-first-article/README.md) | [Passive Focus flex](display-flex-thin/README.md) · [V7 Fusion assembly](mechanical/fusion360/V7/README.md) · [Neptune 4 print files](mechanical/print-v7-exam/README.md) |
| Rev1 open bench | [Main KiCad project](popcalc.kicad_pro) · [231-placement first-article package](fabrication/rev1-20261129-single-sided/RELEASE.md) | [Rigid Focus adapter](focus-display-adapter/README.md) · [Straight cable](focus-bench-cable/README.md) · [Bench fixtures](mechanical/home-bench/README.md) |

The thin board integrates the 1.8 V LCD supply and reset buffer. Its D50 sits in the top bar and its camera flex terminates at bare J60 lands. Front-mounted J2 mates vertically with the wires exiting toward the left edge. [D50 fitting and test](docs/exam-mode-hardware.md) · [Camera stock-tail fit](validation/stock-camera/README.md) · [Battery connector and polarity](docs/battery-selection.md)

Start with the [first-article guide](../docs/first-article-release.md) and [open-bench bring-up](../docs/home-build.md). The [speaker carrier](speaker-contact-carrier/README.md) and [battery qualification](docs/slim-portable-power.md) have separate checks.

[Engineering handoff](../docs/AI_HANDOFF.md) · [Single-sided validation](validation/single-sided-20261129/README.md) · [28 November audit baseline](validation/repo-audit-20261128/README.md)
