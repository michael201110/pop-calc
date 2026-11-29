# Camera Module 2 host integration proposal

## Current connector footprint — 26 October 2026

The review now contains `Connector_popcalc_review.pretty/Amphenol_SFW15R_1x15_P1.00mm_Horizontal.kicad_mod`, assigned to J1. It follows FCI customer drawing **JSA 95855 Rev AE**, component-side recommended land pattern, and JSA 95854's 15-contact dimensions. The original manufacturer's 2009 drawing is reproduced on [page 3](https://www.alldatasheet.com/html-pdf/542940/FCI-CONNECTOR/SFW15R-1STE1LF/3075/3/SFW15R-1STE1LF.html); the [current manufacturer product page](https://www.amphenol-cs.com/product/sfw15r1ste1lf.html) identifies the exact lower-contact 15-position part. Nominal contacts are 0.6 × 2.0 mm on 1.0 mm pitch, numbered left-to-right from pin 1 in the component-side view. The two unnumbered retention lands are 0.7 × 4.2 mm, 16 mm apart, their upper ends 1.0 mm below the contact-land upper ends. The rectangular body and extended slider courtyard are provisional layout envelopes, not manufacturer-specified courtyard or checked physical fit.

Native KiCad loaded the footprint and independently checked all 15 numbered pads and both retention pads against these dimensions. The CSV and exported native netlist pin tests pass. Default **and genuinely expanded** ERC each report **0 errors / 10 warnings**, all isolated review interface labels; the former blank-footprint filter warning is resolved. Full commands and results: `D:/popcalc-offload/camera-connector-land-verified-20261026/results.json`. The old review schematic contained extra trailing expressions after its first root; `make_review.py` now builds a single valid root. The earlier file and generator were preserved in `D:/popcalc-offload/camera-connector-maker-drawing/`.

**Still open:** real cable end/contact orientation, socket/body fit, final CSI routing, camera-enable GPIO choice, switched-power/I²C backfeed and sequencing. This remains a connector-only review and is not an integrated camera circuit. Production PCB and schematic were not changed by this step.

**Isolated engineering review only. Not a production schematic, PCB footprint, or released design.** The camera replacement is authorized at the part-selection level; this directory records the host contract and integration boundary. It does not modify the production schematic, PCB, or Fusion files.

## Selected module and evidence

Raspberry Pi Camera Module 2, SC0023 (IMX219), uses the standard 15-contact CSI host interface. The numbered mapping below is transcribed from Raspberry Pi's Camera Module V2.1 schematic. The exact module's 3V3 input is internally regulated; it has its own 24 MHz oscillator and 1.8 V sensor-side I2C translation/pullups. Do not add a host MCLK, camera reset, or camera PWDN pin based on the old raw-head interface.

Primary references:

- [Raspberry Pi Camera Module V2.1 schematic](https://datasheets.raspberrypi.com/camera/camera-v2-schematics.pdf)
- [Raspberry Pi Camera Module V2 product page](https://www.raspberrypi.com/products/camera-module-v2/)
- [Amphenol SFW15R-1STE1LF product page](https://www.amphenol-cs.com/product/sfw15r1ste1lf.html) — exact connector MPN from Raspberry Pi's module schematic.

The included `sc0023-host-pin-contract.csv` is the proposed host-side mate contract, not evidence that an arbitrary 15-pin cable has correct contact orientation. Use the official Raspberry Pi cable or a verified standard camera cable and document its end orientation.

## Host changes relative to the existing camera sheet

- Preserve all CSI differential names and polarity: D0N/P → `CSI_DATAN0/P`, D1N/P → `CSI_DATAN1/P`, clock N/P → `CSI_CLKN/P`.
- Keep the existing switched `CAM_3V3` supply path (U5; controlled by GPIO31 `CAM_PWR_EN`) on connector pin 15. Raspberry Pi's module schematic does not provide a published host-current maximum here; do not infer a current rating or regulator margin from typical/example values.
- Add pin 11 `ENABLE` as `CAM_MODULE_ENABLE_REVIEW`. It must remain low until `CAM_3V3` is valid, then be driven high for operation. The old `CAM_PWDN` (GPIO26) and `CAM_RESET_N` (GPIO27) are not pins on this module interface. GPIO27 is drawn only as a review candidate for enable; it is not a committed allocation.
- Retain I2C pins 13/14 on `CTRL_SCL` (GPIO11) and `CTRL_SDA` (GPIO10). Confirm host-side 3.3 V pulls and address/bus sharing in the system integration; do not add duplicate pullups by assumption.
- Pin 12 IO1 is NC in the CM2 schematic. `CAM_POSITION_N` (GPIO51) remains an unrelated actuator/position boundary and is not connected to this module.

## Connector footprint status

The exact MPN, lower-contact orientation and the manufacturer-recommended copper land pattern are documented and checked as described above. The old 0.5 mm Hirose suggestion is incompatible with the standard 1.00 mm cable. Stencil/paste process, body envelope, courtyard, physical sample and mating cable orientation remain to be qualified before release.

## Validation boundary

`verify_review.py` enables the normally ignored diagnostic categories in a separate project copy. Both the CSV contract and every actual native J1 pin/net mapping pass, and native KiCad checks the source-derived footprint. `--severity-all` alone does not enable ignored categories. Current default and expanded ERC results are 0 errors / 10 warnings, as documented above.

Reproduce with `python hardware/rev1/proposals/camera-module2-host-review/verify_review.py --output D:/popcalc-offload/camera-review-FRESH-NAME`.

`sc0023-host-review.kicad_sch` is a native connector-only review sheet with a generic 15-pin symbol and the local footprint. It wires all 15 numbered contacts to the exact contract names; pin 12 is explicitly NC. The GPIO27 candidate remains an integration note, not a system allocation. `sc0023_pin_contract_test.py` checks the CSV contract; `sc0023_netlist_test.py` checks actual KiCad connector pad-to-net assignments against an exported netlist. Both tests pass.

The ten isolated-label ERC warnings exist because this standalone sheet deliberately omits the application endpoints. They must be resolved by real connections in the full project; they have not been waived. The schematic does not establish a complete camera interface or a production-ready PCB.
