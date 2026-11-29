> Current architecture assessment: Phase 6 summary (archive reference `phase6-summary.md`), [module revision/domain qualification](module-qualification.md) and [four-board PCB candidates](pcb-architecture.md). The historical NRW32 description below is not proof of a delivered module revision. A manufacturer-derived88-pad footprint is now assigned; complete circuitry and manufacture remain gated.

> Phase 4 display reset: minimum 3.5 inches, HD preferred, touch optional, flexible enclosure. Older compact-display targets in this historical circuit analysis are superseded by [display selection](display-selection.md) and [mechanical constraints](mechanical-constraints.md). Existing circuitry/allocation remains unchanged.

# Hardware architecture - Phase 3

Status: initial battery-powered schematic foundation, 2026-10-19. Manufacturer pin/topology review and static connectivity checks are complete for the documented circuit; load stability, real parts, thermal behavior and enclosure fit are not established. See verification matrix (archive reference `hardware-verification.md`).

## Module and interconnect

The same Waveshare **ESP32-P4-Module V1.1 base 16MB-flash variant** remains U1. It includes ESP32-P4NRW32 with 32MB in-package PSRAM, onboard C6, GD25Q128ESIG flash, clocks, core converter, LDOs, bypassing and RF matching. The three-unit custom symbol represents all 88 external module pads. No second C6 or external PSRAM is added.

U1 pads84/85/86 receive regulated +3V3. Pad84 VBAT is the low-power supply, not raw cell input. GPIO0/1 are occupied by the module crystal; GPIO14-19 by C6 SDIO; GPIO6 by C6 GPIO2 handshake; GPIO54 by C6 CHIP_PU. These links and the strapping policy are unchanged. GPIO45/46 now drive charger EN1/EN2; GPIO47 drives display precursor power; GPIO48 is spare. GPIO34/36-38 remain externally untouched, GPIO35 is only the deliberate boot control. [Full pad allocation](pin-allocation.md).

Module dimensions25x25mm/pitch1mm are published, but shield height, recommended carrier lands and the actual shipped PCB/silicon revision are still unresolved. The old NRW32 silicon documentation is EOL; verify a sample/current module rather than assuming a future X revision is interchangeable. No module footprint is assigned.

## Power flow

Protected 1S pack ->2.5A F1 ->BQ24074 BAT; USB5V ->BQ24074 IN. The charger provides SYS_RAW from its power path and battery supplement. **TPS63070 U4 now converts SYS_RAW to REG_3V3.** JP3 selects REG_3V3 or the separate J3 bench3.3V input onto the module's +3V3 rail. There is no hard parallel connection and no direct SYS_RAW-to-module link. Use one shunt, change only unpowered.

Charger current/timer components, EN controls, local bypassing and default charge disable are implemented. JP1 remains open until an actual protected 4.2V pack and10k NTC are qualified. A0.5A programmed charge setting is a proposal, not an approved pack specification. USB100/500/suspend permission firmware is still required. Typical active use can consume nearly the whole USB500 input; simultaneous charging is conditional on available power.

The converter uses a datasheet-derived3.3V divider,1.5uH reference inductor and98uF nominal output filter, PFM/PWM mode, input cutoff, hardware OFF and a PG test pad. Its low-Vin stability/current/startup/thermal envelope requires tests, and its footprint remains unassigned. Q1/Q2 automatically disconnect the battery-monitor feed when the main rail is off; Q3/R45 discharge the ADC node. R4/R5/C6 are a 10k/10k and100nF divider/filter. Finite rail-collapse injection/leakage and ADC calibration remain to measure. See [complete power design and calculations](power-budget.md).

U5 and U6 add default-off camera/display 3.3V precursor switches with controlled discharge. These are real load-switch circuits, not complete camera/display rail sets or trusted exam isolation. Sensor-specific regulators, panel 3.0V VCI, an LED boost driver, sequencing and I/O isolation remain missing. TP7/TP8 provide rail bring-up access.

## Sheet map

| Page | Section | Current state |
| --- | --- | --- |
| 1 | System overview | Nine subsystem sheets and named hierarchical connections |
| 2 | Processor | Same88-pad module, bypass proposal, allocated signals and explicit carrier NCs; three new power controls |
| 3 | Power | Charger, buck-boost, cutoff/OFF, selector, fuse and automatic monitor; pack/loop/thermal qualification pending |
| 4 | USB-C | Existing sink/device serial-JTAG circuitry preserved; connector mechanics and further protection pending |
| 5 | Display/touch | LANDSCAPE; smaller-panel study, preserved DSI interfaces/default-off switch; no replacement connector |
| 6 | Keypad |49 switch/diode paths preserved byte-for-byte; 49-key physical study added; comfort and sleep/logic margin tests pending |
| 7 | Camera | CSI/control reservations plus default-off precursor supply; no sensor/FPC/motor circuit |
| 8 | Storage | Existing microSD/I2C/expansion reservations; no socket |
| 9 | Debug | Existing P4 boot/reset, C6 service UART/boot and test pads preserved |
| 10 | Exam | Untrusted request LED/input reservations; independent trusted restrictions unresolved |

Global +3V3/GND remain proper power nets. Other cross-sheet controls use hierarchical labels and matching parent nets. No fake endpoints were added for ERC appearance. The native PCB is unchanged, unrouted and without an outline.

## Display and mechanical decisions

The display is physically **LANDSCAPE**: native 480x800 would become 800x480. All three previous 3.5-inch touch assemblies are too wide (82.94-93mm), so the H035B22 recommendation for the enclosure is withdrawn. The [exact 2.8-inch H028A16 mechanical study](display-selection.md) uses a 69.2x50mm IPS/CTP assembly; SPI allocation and 320x240 resolution remain proposed tradeoffs, with no electrical replacement implemented. A complete approximately 2.8-inch 640x480 DSI/CTP assembly remains the preferred sourcing goal. Waveshare SKU22028 now has a vendor P4 driver path, but its complete dimensions have not been verified. A raw panel supply is separate from the P4 MIPI PHY supply.

Preserve **162x77x13-14mm**. The former portrait height calculation is withdrawn. The dimensioned front study (archive reference `../mechanical/front-panel-1to1.svg`) leaves 87.8mm for all49 keys; the preferred horizontal-navigation configuration occupies86.5mm. Geometric fit is demonstrated for this provisional layout, not comfort or 3D mechanism fit. Separate module/flex/battery regions, unknown camera/module dimensions, key travel and final cam seating remain constraints. At13mm the proposed insertion motion conflicts with the key/battery stack unless the carrier mechanism changes. Metal requires a qualified RF window. See [local sections, budgets and assembly assessment](mechanical-constraints.md).

## Exam restrictions and next work

C6 and P4 share module power. C6 reset is a firmware restriction, not an independently switched radio supply. Camera precursor power cut does not isolate every sensor rail or data/control backfeed. D50 is a software request indication, not trusted exam-state proof. Technical restrictions and examination-board approval remain separate work.

Next: confirm module/land pattern and panel revision, select a protected pack/NTC and mechanical envelope, verify regulator/fuse/charge/transient operation, complete USB policy and panel/camera supplies/isolation, then build insertion CAD/mockups before placement or routing. [Detailed decisions](design-decisions.md), ERC audit (archive reference `erc-audit.md`), [validation](validation.md).
