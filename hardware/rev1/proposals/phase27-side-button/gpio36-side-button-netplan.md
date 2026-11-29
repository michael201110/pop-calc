# Side-button GPIO comparison — isolated proposal

**Status: GPIO36/module pad63 approved as the target mapping; switch/circuit remain review-only.** The owner chose the recommended option in the explicit GPIO36-versus-GPIO48 question; see `decision.json`. Production pad63 is still NC. The confirmed function is a momentary sleep/wake request with the separate internal service-OFF retained. GPIO36 is a Light-sleep candidate, not qualified Deep-sleep wake. EVPAT2L1B000 remains the mechanical reference: its contact/ground land assignment and shaped PCB-edge notch/fit remain unresolved, including the documented3.322865mm³ overlap. No footprint, PCB or Fusion change is approved by the GPIO decision.

## Recommendation

Carry GPIO36 forward as the preferred simple soft-request candidate, subject to boot/eFuse and layout review. The carrier allocation lists U1 pad 63 / GPIO36 as NC; GPIO34 pad 61 is already `FLASH_MISO`, GPIO35 pad 62 is the live active-low `P4_BOOT_N`, and GPIO48 pad 76 remains NC and unapproved. The current board netlist and GPIO allocation file support these assignments. GPIO36 is a strapping pin, but its reset behavior is manageable for a momentary request input: normal SPI boot is selected by GPIO35 HIGH regardless of GPIO36, and GPIO36 becomes ordinary GPIO after reset. With GPIO35 LOW for joint-download mode, GPIO36 must remain HIGH, which an external pull-up supplies when the side button is released.

Candidate isolated net: U1 pad 63 / GPIO36 to `POWER_REQUEST_N`; fit a 10 kΩ pull-up to the confirmed 3.3 V VDD_IO_4 rail; place 100 nF from the GPIO node to GND; route the EVPAT NO contact from the GPIO node through 1 kΩ to GND. Nominal closed-contact current is about 0.30 mA and the pull-up/capacitor rising time constant is 1 ms. These are study values, not released component selections or timing qualification. The 3.3 V contact bias is above Panasonic’s stated 2 V lower contact-rating condition; confirm the exact condition in the controlled datasheet and qualify the selected part/current before release.

The native isolated circuit review is [gpio36-side-button-review.kicad_sch](../../../../docs/kicad-history.md#review-projects). It uses existing routine-passive selections RC0603FR-0710KL (10 kΩ), RC0603FR-071KL (1 kΩ), and CC0603KRX7R7BB104 (100 nF); these are study MPNs, not an order release. KiCad 10.0.5 default ERC reports 0 errors / 0 warnings; expanded ERC, run with the normally ignored footprint-filter, single-global-label, four-way-junction, and simulation-model checks set to warning in an isolated project copy, also reports 0 / 0. The exported netlist confirms the switch footprint is blank and all passive MPNs, 0603 footprints, and pad-to-net assignments. KiCad's generic `Switch:SW_Push` symbol has no footprint-filter property, so native ERC does not raise a missing-footprint warning for that blank field; the mechanical blocker remains explicit in this review. Detailed logs/netlist/results are under `D:/popcalc-offload/phase27-side-button/`.

At nominal 3.3 V with 1% resistors, the pressed input divider is 0.295–0.305 V and contact-path current is 0.297–0.303 mA, before input leakage. Using nominal 100 nF, the 10 kΩ/100 nF time constant is 0.99–1.01 ms; the node reaches the datasheet VIH minimum of 0.75×VDDIO in about 1.37–1.40 ms. At the stated 3 ms strap hold, the nominal rising step reaches 94.9–95.2% of the rail. This is an analytic screen, not reset or strap qualification. For joint download, release the button before CHIP_PU rises and keep it released through the 3 ms hold so GPIO36 remains HIGH while GPIO35 is LOW.

GPIO36 reset sampling needs two explicit checks. Espressif specifies a 3 ms strap hold interval after CHIP_PU rises; the proposed 10 kΩ/100 nF network has a 1 ms rising time constant and should be verified against VIH and the real reset/power sequence. Also inspect `EFUSE_UART_PRINT_CONTROL` on the actual module revision: GPIO36 selects UART0 ROM-message printing when that eFuse is 1 or 2 (and is ignored at the default 0 or setting 3). Pressing the side button through reset can therefore affect UART0 boot logs on units with eFuse settings 1 or 2. USB Serial/JTAG ROM printing has separate control. Actual module/silicon/eFuse state is not established by the carrier schematic.

The GPIO36 path uses the same 3.3 V I/O bank as GPIO34 and is simpler than adapting a 3.3 V contact to GPIO48’s documented 1.8 V VDD_IO_5 bank. It does not create a hard-off function; it is only a soft request. Light-sleep wake remains conditional on retaining the required IO/peripheral power domains and firmware configuration.

## Options

| Candidate | Benefit | Main unresolved issue | Assessment |
|---|---|---|---|
| GPIO48, direct contact with internal pull | Few parts; leaves GPIO36 unused | GPIO48 is in the 1.8 V domain; 1.8 V is below EVPAT’s stated 2 V contact-rating condition, and internal pull strength/bias current are not yet qualified | Do not select with EVPAT on current evidence |
| GPIO48, 3.3 V contact plus transistor level interface and 1.8 V GPIO pull | Preserves a 3.3 V contact bias and GPIO48 allocation | Adds a transistor, bias/pull parts, power sequencing and leakage/ESD checks; not a galvanic isolator; exact switch contact-current limits still need confirmation | Viable fallback if GPIO36 is unavailable, but higher circuit complexity |
| GPIO36, 3.3 V pull-up, RC, and series contact resistor | Uses exposed NC GPIO36 and existing 3.3 V bank; straightforward single-domain active-low input; released button leaves GPIO36 HIGH for download boot | Strap hold, ROM-print eFuse behavior, placement/route, contact life/current, and wake policy need review | Preferred study path; not approved for allocation or production |

## Boundaries and release checks

- Keep SW53 separate; do not parallel or repurpose it. It is the maintained regulator inhibit, not a momentary request input.
- Keep the EVPAT body/notch/land/actuator overlap blocker visible. A GPIO choice does not establish that the switch fits. Page 3 provides a reference land pattern but not an unambiguous dimensional assignment of all numbered copper lands; the review schematic therefore leaves the switch footprint blank. Do not infer or transfer a footprint or modify Edge.Cuts from this study.
- Confirm VDD_IO_4 voltage and route at the module/carrier, GPIO36 pad access, module and P4 revision, `EFUSE_UART_PRINT_CONTROL`, ROM logging expectations, and strap timing with the real reset circuit.
- Review resistor/capacitor exact MPNs and voltage/tolerance, contact minimum load/current conditions, ESD, debounce, and firmware active-low request/wake behavior.
- Only the isolated review schematic and its generator are new. No production schematic/PCB/Fusion/BOM/firmware/shared-library change or GPIO allocation update is included here.

## Primary evidence

- [Espressif ESP32-P4 Series Datasheet v0.7, sections 2.6, 3.1 and 3.3](https://documentation.espressif.com/esp32-p4_datasheet_en.html): GPIO35–38 strap mode, GPIO36 ROM-print control, and 3 ms strap hold interval.
- [Espressif ESP Hardware Design Guidelines: P4 schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/schematic-checklist-esp32p4.html): strapping pins are sampled at reset and then operate as regular GPIO.
- [Espressif esptool P4 boot-mode selection](https://docs.espressif.com/projects/esptool/en/latest/esp32p4/advanced-topics/boot-mode-selection.html): GPIO35 LOW enters serial bootloader; GPIO36 must be HIGH for reliable download mode.
- Repository evidence: `hardware/validation/phase27-current/gpio-allocation.csv`, `hardware/validation/phase27-current/connectivity.json`, and `docs/phase26c-handover.md`.
