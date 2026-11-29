> For the current PCB, Focus display and Neptune print files, see the [current home-build guide](home-build.md). This page records an earlier prototype.

# Phase 27 staged home-build and recovery guide

**Prepared procedure; not performed. The current design cannot yet be ordered as a complete working calculator.** The unified four-layer PCB is routed, double-sided (battery connector J2 on B.Cu; exam-mode LED D50 on F.Cu), compact-power and DRC/ERC-clean, with 232/232 physical footprints modeled. A mapped bare-board and assembly package exists at `hardware/fabrication/rev1-20261112-battflip/`; 177/232 references are on LCSC and four consignment lines remain. J2's harness pinout, access and enclosure clearance need physical confirmation. Display, camera, motor, power and mechanical integration still have explicit gates. Obtain fresh schematic-to-board and footprint reports before ordering; historical counts in this guide are not release evidence. Do not energise the incomplete design.

## Choose the assembly route

**Professional SMT assembly is the practical first-board route.** Once the designer completes layout and releases fabrication data, supply the fabricator/assembler the reviewed four-layer stack, BOM with exact orderable MPNs, placement data, assembly drawing, paste/stencil requirements, polarity markings and normally-unfitted controls. Require explicit acceptance of TPS63070 RNM0015A's 0.15 mm pad gaps and exposed-pad soldering; the project-wide 0.20 mm rule is not silently relaxed. Ask for inspection appropriate to the fine-pitch/hidden joints and a defined rework policy. No component substitution without review. Returned boards still need the staged electrical tests below.

**Advanced DIY is a possible reflow/rework route, not a soldering-iron-only build.** It requires demonstrated fine-pitch SMT work, a controlled stencil/paste/reflow process, magnification, ESD handling and suitable inspection/rework tools. Follow the actual component/module thermal profiles and moisture handling; do not invent a universal reflow recipe. Practice the regulator/charger/module assembly on a coupon before risking the complete board. Keep the cell, display and camera flex away from hot work. If the fine-pitch or hidden joints cannot be inspected/reworked reliably, outsource those placements and complete accessible connectors/mechanics at home. The Waveshare module already contains the processor/C6/boot memory; do not attempt to hand-assemble a bare P4 in its place.

Required bench equipment: a correctly rated isolated/current-limited regulated supply, DMM, oscilloscope with suitable probes and safe grounding, magnification, ESD work surface, identified USB/programming connection, and any load fixture required by the approved power test. Exact supply-current limits, allowable ripple/temperature and motor force limits must come from the approved subsystem test plans; no arbitrary universal current setting is supplied here.

## Actual sourcing status

Reference-level parts review (archive reference `../hardware/validation/phase27-j1-approved/prototype-parts-review.csv`) is a historical snapshot, not the current production netlist or a released order BOM. Use the current [production BOM](../hardware/rev1/bom.csv), regenerate the review after the electrical audit, and verify exact orderable parts, fitted quantities and supplier availability. Test pads are not bought parts; required peripheral circuits remain incomplete. Historical CSV prices are UNKNOWN. The existing review commands are:

```powershell
python hardware/tools/phase27_electrical_audit.py --approved-j1
python hardware/tools/phase27_parts_review.py --approved-j1
```

| Item | Exact current selection or proposal | Source / known price |
|---|---|---|
| Processor module | Waveshare ESP32-P4-Module, intended 16 MiB boot flash; identify delivered SKU/revision | [Manufacturer](https://docs.waveshare.net/ESP32-P4-Module/); price UNKNOWN |
| Front keys | Panasonic EVP0AFB65 is the production MPN field for SW1–49 | [Manufacturer](https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65); price UNKNOWN |
| Camera | **Arducam B006603** is the prior owner selection but cannot be integrated safely from the published module documentation: exact flex pin map and module supply details are missing. Recommended documented replacement candidate for engineering evaluation: **Raspberry Pi SA36VA30P Camera Module 3 Sensor Assembly**, orderable as one piece with official reference schematic, BOM and product brief. It has a 5cm minimum focus range and 2-lane RAW10 interface; exact 30-pin carrier/pin map, pop-up fit and P4 driver work remain open | [Raspberry Pi product brief](https://datasheets.raspberrypi.com/camera/sensor-assembly-product-brief.pdf); [official reference schematic](https://pip-assets.raspberrypi.com/categories/1207-design-files/documents/RP-008969-SD-3-Raspberry%20Pi%20Camera%20Module%203%20Reference%20Schematic.pdf); [Farnell order-one listing](https://jp.farnell.com/en-JP/raspberry-pi/sa36va30p/wide-camera-mod-3-sensor-assy/dp/4737262) |
| Display and touch | **Newhaven NHD-3.5-640480EF-MSXP-CTP**, owner-approved; DigiKey UK, Mouser EU and TME support one-piece purchase. Exact Rev 4 datasheet and connector specifications are available | [Newhaven Rev 4 datasheet](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf); TFT connector [Hirose FH12-40S-0.5SH(55)](https://www.digikey.co.uk/en/products/detail/hirose-electric-co-ltd/FH12-40S-0-5SH-55/1110388); touch connector [Molex 52271-0679](https://www.digikey.co.uk/en/products/detail/molex/0522710679/1960704) |
| External storage | Winbond W25Q512JVEIM approved production schematic integration; no PCB synchronization or physical qualification | [Manufacturer datasheet](https://www.winbond.com.tw/resource-files/W25Q512JV%20DTR%20RevD%2006292020%20133.pdf); price UNKNOWN |
| USB-C J1 | GCT USB4105-GF-A, connector-only approval received; production schematic/BOM assigned; physical mating and whole-port policy open | [Manufacturer drawing](https://gct.co/files/drawings/usb4105.pdf); [dated sourcing evidence](phase27-usb-connector.md), not a fresh quote |
| Charger / regulator | Production BQ24074RGTR / TPS63070RNMR; not physically qualified | [BQ24074](https://www.ti.com/product/BQ24074), [TPS63070](https://www.ti.com/product/TPS63070); prices UNKNOWN |
| Battery | Approved baseline is a **605090 generic protected 1S LiPo form factor**; exact finished-pack MPN with controlled maximum dimensions, protection, current rating and NTC is still open. Jauch LP504783JU+PCM+2 WIRES 70MM is a documented, qty-1 sourceable nearby candidate, not an approved replacement or verified fit; its 2-wire harness has no pack NTC | [Jauch datasheet](https://www.jauch.com/downloadfile/5bf5298f52375248960e4084a3fd7208a/2050mah_-_lp504783ju_1s1p_2_wire_70mm.pdf); [DigiKey UK listing](https://www.digikey.co.uk/en/products/detail/jauch-quartz/LP504783JU-PCM-2-WIRES-70MM/21725020) |
| Camera motor | **INEED IND-GM-609-5.14**, owner-approved; a quantity-1 DigiKey UK listing and manufacturer catalogue exist. The catalogue lacks a torque-speed/stall curve and the exact shaft variant must be confirmed before coupling; single-item marketplace shipping was unusually high in the recorded quote | [INEED catalogue](https://www.ineed-motor.com/Content/upload/PDF/2020642320/e-Catalogue-of-6mm-Standard-Planetary-Gear-Motors.pdf); [DigiKey UK listing](https://www.digikey.co.uk/en/products/detail/ineed-motor/IND-GM-609-5-14/15796058) |
| Driver, dynamic flex and battery thermal protection | Not yet fully selected and qualified. Keep charging disabled. These are concrete schematic/mechanical closure items, not permission to substitute a different core component | See the actual production BOM and [component-selection record](../hardware/docs/component-selection.md); do not buy from placeholders or nominal size codes |

Use the actual approved production flash circuit rather than adding a duplicate isolated-review BOM. The Newhaven panel and INEED IND-GM-609-5.14 have quantity-one purchasing paths; their electrical/mechanical integration still needs closure. The Arducam B006603 is not wired because its module electrical details are unpublished. The more documented Raspberry Pi SA36VA30P is the recommended camera engineering candidate, pending carrier/pin-map, driver and mechanical checks. No exact 605090 pack meeting both sourceability and documentation requirements has been found; keep charging disabled. J1 approval covers the connector only. No total prototype cost is justified yet.

## Gate A — files before any board order

Require a reviewed schematic with all essential circuits, exact approved parts and land mappings; designer-completed placement/routing; resolved 44 key-centre differences; fresh ERC/DRC/parity reports; approved fabricator stack and local regulator rule; matching board STEP/Fusion coordinates; and approved height/assembly/fastener tolerances. Reopen the actual manufacturing package and inspect every copper/outline/drill/paste layer. Keep charging disabled. Gerber generation alone is not acceptance.

## Gate B — unpowered assembly inspection

1. Keep J2/battery disconnected, JP1 open with no shunt, and all power sources/USB/service adapters removed. Photograph both PCB sides and record board revision/component substitutions; reject undocumented substitutions.
2. Check polarity, solder bridges, missing passives, exposed-pad joints and connector orientation against the released assembly drawing. Check rail-to-ground resistance/diode behavior with an unpowered meter and the approved reference expectations. A continuity beep is not a universal short test, and no arbitrary resistance threshold is invented.
3. Confirm the three source-selector nets below remain separate with no shunt. Verify the open charge-enable control cannot accidentally contact ground. Do not insert a header/shunt from an old BOM without the actual assembly instruction.
4. Inspect flex latches, key alignment and camera guides with power off. Do not force the battery or moving parts into an interfering cavity. No 6.5 mm battery is qualified by the nominal 6 mm CAD reservation.

### Current keeper service provision — native v12

The saved native model contains six removable guide keepers at deviceY75/116/164 mm, both sides. Their pin windows now have0.40 mm longitudinal clearance; this does not qualify the existing0.02 mm vertical fits or the chosen printing process. Use FIT-STUDY files for unpowered process/fit evaluation, not as an already qualified full assembly kit.

Work unpowered. Release the rear cover only after its fasteners and the required harness slack/disconnections are accessible; the native rear-lift fixture assumes the battery/harness already released. Remove the rear, then the required battery/camera/PCB assemblies under the qualified service sequence. Support the keycaps in a fixture. Slide left keepers4 mm toward+X and right keepers4 mm toward−X before lifting them; remove all six before lifting the guide. The native test passed209 discrete service poses/13 locking cases. It does not prove finished connector access or model gravity, harness slack, assembly force or wear. Do not force tight parts or infer switch overtravel from the0.24 mm nominal stop-plus-guide-play bound. [Current native evidence](phase27-mechanical.md) and the SD recovery/report files retain the exact sequence and remaining gates.

## Gate C — isolated calculator-core bench power

Use the approved bench plan with **battery absent and JP1 open**. The existing intended first-power route is regulated 3.3 V at J3, not 5 V or raw cell voltage. With all sources off, install only JP3 positions 2–3 for BENCH to system; leave 1–2 open. Do not bridge all three pins. The current BOM selects J3 JST BM02B-ACHSS-GAN-ETF, J4 BM03B-ACHSS-GAN-ETF and JP3 Samtec TSM-103-01-L-SH. Verify the actual fitted parts, mating harnesses, physical pin-1 marks and released netlist before wiring; selection does not establish connector fit or safe back-power behaviour.

Begin on the identified Waveshare module or an explicitly reviewed core-only population, with unqualified peripherals absent. The additional flash is now in the production schematic: a populated chip cannot be treated as disconnected by software. Qualify its reset/strap/rail conditions on the controlled fixture before powering a board carrying it; no ad hoc pin lifting or trace cuts are prescribed. Prevent back-power through USB and UART. Set the bench voltage and current limit from the identified module/board test requirements before connection. Observe TP13 and the supply current during power-up. Stop and remove power for current limiting, unexpected heating, unstable voltage, smell or ambiguous wiring. Do not repeatedly power-cycle a fault hoping it clears. A selected USB socket is not permission to power simultaneously from two sources.

| Verified source item | Pin / actual net | Use and restriction |
|---|---|---|
| J3 bench | 1 BENCH_3V3; 2 GND | Regulated 3.3 V only; verify physical orientation and harness |
| JP3 source selector | 1 REG_3V3; 2 +3V3; 3 BENCH_3V3 | One source shunt; change only unpowered |
| JP1 charge control | 1 CHG_DISABLE; 2 GND | Keep OPEN/unfitted; closing permits charging |
| J2 pack | 1 PACK_CONN_P; 2 GND; 3 PACK_NTC | Leave disconnected; final pack harness/polarity unknown |
| J4 C6 UART | 1 target RX; 2 target TX; 3 GND | Cross TX/RX only after voltage/off-state qualification; no power pin, not RS-232 |
| TP1 / TP2 | P4_EN / P4_BOOT_N | Monitor/reset/download controls only through the approved interface |
| TP3 / TP4 / TP5 | C6_UART_TX / C6_UART_RX / GND | Service observation; avoid driving an unpowered module |
| TP6 | REG_PG | Regulator status, not a power source |
| TP7 / TP8 | CAM_3V3 / LCD_3V3 | Precursor switched rails, **not qualified complete panel/sensor supplies** |
| TP9 / TP10 | SYS_RAW / REG_3V3 | Observe separate power-stage tests; not the bench input |
| TP11 / TP12 / TP13 | PACK_P / GND / +3V3 | TP11 is after F1, distinct from J2 PACK_CONN_P |

This map is taken from [current native connectivity](../hardware/rev1/connectivity.json), not guessed connector photographs. Probe ground only at an appropriate verified ground point; a grounded scope clip can short an incorrectly referenced circuit.

## Gate D — firmware, diagnosis and recovery

Use [Phase 27 firmware instructions](phase27-firmware.md) with a positively identified module, silicon build profile and programming port. Record chip/flash identity, firmware hash, boot log, reset cause and memory diagnostics. Cross-compilation is not a passed device test. Start with headless calculator diagnostics; exercise numerical/exact evaluation, key simulation, cancellation and persistence before adding peripherals. Preserve existing storage and back it up before destructive tests; never silently erase/format to clear an error.

If startup fails: disconnect power and optional peripherals; inspect shorts/polarity; confirm JP3 route and actual TP13 voltage; verify the identified USB/UART interface and target profile; then capture the boot-ROM/reset log. Use the released P4 reset/boot controls to recover only the identified device. Do not burn eFuses, change strap wiring or issue whole-flash erase as a generic fix. If only C6 communications fail, use its separate documented service interface; do not repurpose internally reserved P4 GPIO6/54. No automatic hardware flashing is part of this guide.

## Gate E — separate power stage, then peripherals

Validate BQ/TPS power stages independently with suitable dummy loads before exposing the module or display to an unverified regulator output. Confirm source isolation, startup, OFF/PG, load steps, ripple and thermal behavior using [the existing power qualification procedure](../hardware/docs/power-qualification.md). The selected Newhaven TFT accepts 2.5–3.3 V and is specified at 3.0 V; do not connect the nominal 3.3067 V system rail directly. Its touch controller accepts 2.7–3.6 V, and the backlight is current-driven (19.2 V typical at 40 mA, 50 mA maximum), so it requires a correctly limited boost driver. USB input policy and batteryless high-load operation are unresolved; do not increase USB current assumptions to overcome a brownout.

Add one approved subsystem at a time, power off for each wiring change, and retain pass logs before proceeding:

1. Keyboard: confirm every physical identity and exact centre alignment; test normal/held/repeated/simultaneous input and recovery. The mechanically revised spacing must not be reverted to fit stale PCB coordinates.
2. Display: only after final FPC/rails/reset/backlight approval; run colour/glyph/partial-update tests at conservative approved brightness. Do not power the LED string directly from 3.3 V.
3. Flash: follow the existing Phase 23D controlled fixture procedure (archive reference `../hardware/docs/phase23d-flash-bringup.md`) and [standalone diagnostic README](../firmware/diagnostics/flash23d/README.md) exactly. It supplies identification, guarded scratch regions, strap/CS/rail tests, address-boundary checks and safe recovery. Do not replace that with an unrestricted full-chip write test or attach independently powered endpoints.
4. Camera: only after the selected head's pinout, carrier, rails, clock, driver and flex are verified; first capture with the mechanism stationary. Keep a known image/checksum and record CSI errors before attempting motion.
5. Motor: only after the actual motor/driver/end-stop/current-limit design is approved. Test drive-off defaults, both end states, obstruction and bounded stop on an external protected fixture before connecting the camera flex. A timeout alone is not a mechanical force limit.

## Gate F — battery and enclosure acceptance

Battery operation and charging are separate from a successful bench-powered calculator. Obtain the exact protected finished-pack drawing, NTC curve, polarity/current/temperature limits and supplier expansion allowance; verify the native enclosure fit. Execute the approved battery/charger/thermal/fuse tests before connection or charge enable. **JP1 remains open until physical qualification and explicit release.** Do not compress the pouch, move insulation into an unbudgeted gap or thin walls to hide the existing conflict.

Only after subsystem tests pass should the final serviceable mechanical assembly be closed. Check keys, cable strain relief, fastener lengths, camera cap, all intermediate stroke positions and side-button function without pinch/contact. Repeat operation while observing rail, thermal and error logs; reopen and inspect for rub marks or cable damage. Camera cycle life, drop behavior, RF performance and battery endurance require actual measurements. Record failures and repair steps rather than marking the home-build complete from CAD screenshots.

