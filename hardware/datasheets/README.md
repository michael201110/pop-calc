# Manufacturer source register

Retrieved/reviewed 2026-10-19. Reference PDFs retain manufacturer copyright and license terms; no project-wide license is applied to them. This folder is evidence, not a fabrication pack. SHA-256 pins the downloaded files because manufacturer URLs can change.

## Waveshare ESP32-P4-Module V1.1 schematic (2 pages)

[Local PDF](module-schematic-v1.1.pdf) | [Manufacturer source](https://files.waveshare.com/wiki/ESP32-P4-Module/ESP32-P4-Module-datasheet.pdf)

U1 external module pins; U8/U12 internal connections; flash, power and clocks. Page 2 is placement, not a dimensioned carrier land pattern.

SHA-256: `f636c5ed01376a41c1a73712a84f1b1e127770c73327f60509fc3a7be8126b56`

## Waveshare ESP32-P4-Module-DEV-KIT schematic

[Local PDF](dev-kit-schematic.pdf) | [Manufacturer source](https://files.waveshare.com/wiki/ESP32-P4-Module-DEV-KIT/ESP32-P4-Module-DEV-KIT.pdf)

Carrier examples for boot/reset, DSI/CSI and SD assignments; not copied wholesale.

SHA-256: `9c0d24ff8f68ad32621f0a07a799ddfb9abc424959cca0ce331bad4acbc173fe`

## Espressif P4 chip revision v1.3 datasheet

[Local PDF](esp32-p4-rev1.3-datasheet.pdf) | [Manufacturer source](https://documentation.espressif.com/esp32-p4-chip-revision-v1.3_datasheet_en.pdf)

Legacy revision-specific straps, electrical limits and EOL status. Confirm actual module chip.

SHA-256: `b2b0ae6fb8e92d23dbbfbd4c79e10ff58d549bac7788a69a8c2b34cdff6c4d8d`

## Espressif current P4 series datasheet

[Local PDF](esp32-p4-datasheet.pdf) | [Manufacturer source](https://www.espressif.com/sites/default/files/documentation/esp32-p4_datasheet_en.pdf)

Current X/v3.x family context; not substituted for legacy module power design.

SHA-256: `fb4f3e91cc2ac519ec08cdec3dac9cb62b546cf5402ead1c5b83595a21bb6bc6`

## TI BQ2407x datasheet SLUS810N

[Local PDF](bq24074.pdf) | [Manufacturer source](https://www.ti.com/lit/ds/symlink/bq24074.pdf)

Section 7 pinout, Section 9 operating modes, ISET/ILIM and timers, Section 10 capacitors/application.

SHA-256: `4fe4e4f9855501f83b400c6932e3098439e51c50539e40dc45b44a8d509e8db1`

## TI TPS63070 datasheet

[Local PDF](tps63070.pdf) | [Manufacturer source](https://www.ti.com/lit/ds/symlink/tps63070.pdf)

Candidate converter only: no final values/placement or output current selected.

SHA-256: `a88ef66f3493156ff6e7da0849de0e0e1068647f2553d08c1844d4a90c5c65ef`

## Vishay 1N4148W datasheet

[Local PDF](1n4148w.pdf) | [Manufacturer source](https://www.vishay.com/docs/86356/1n4148w.pdf)

SOD-123 diode family and polarity; exact order code/BOM still to choose.

SHA-256: `a39b522cdd61e128c49240a6608d162b6e9297dcb2b482b967b2587024525916`

## Online sources and remaining downloads

- [Waveshare module wiki](https://www.waveshare.com/wiki/ESP32-P4-Module): official external-pad table and links to schematic, 3D and PCB packaging drawings. Search-index content was readable; direct English wiki retrieval returned HTTP 403. The Chinese wiki URL did not provide the missing English resources. **Dimensioned packaging drawing/model not downloaded or verified.**
- [Waveshare module product specification](https://www.waveshare.com/product/esp32-p4-module.htm): 3.3V supply, 25 x 25mm module, 1mm castellated pitch, 16/32MB flash variants. Does not establish a recommended carrier land pattern or shield height.
- [Espressif hardware schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/schematic-checklist-esp32p4.html): power/reset guidance, separate USB PHYs, GPIO24/25 default serial-JTAG and GPIO26/27 default FS OTG. Latest guidance uses a 10k/1uF CHIP_PU RC; actual module silicon still needs confirmation.
- [Espressif GPIO summary](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/gpio.html): LP GPIO, ADC channel mapping and GPIO34-38 strap restrictions. Check chip revision-specific electrical limits.
- [Espressif legacy P4 revision documentation](https://documentation.espressif.com/esp32-p4-chip-revision-v1.3_datasheet_en.html): older NRW32 EOL status. [v3.2 upgrade/EOL plan](https://documentation.espressif.com/en/PCN202600801_ESP32-P4_Chip_Revision_v3.2_Upgrade_Chip_Revision_v1.3_Demand_Collection_and_EOL_Plan_Description.html) and [chip marking guide](https://docs.espressif.com/projects/esp-packaging/en/latest/esp32p4/01-marking/index_chip.html) are procurement/revision follow-ups.
- [ST USBLC6-2 datasheet](https://www.st.com/resource/en/datasheet/usblc6-2.pdf): verified online pinout (1/6 I/O1, 3/4 I/O2, 2 GND, 5 VBUS), SOT-23-6 protection candidate. Direct PDF download reset the connection, so this document is referenced rather than vendored.
- [Waveshare 3.5-inch vision/touch development board](https://www.waveshare.com/product/esp32-p4-wifi6-touch-lcd-3.5.htm): panel-class investigation only; no panel/FPC connector or power requirements selected from marketing information.

No pin assignment was taken from a forum or third-party schematic. Module solder geometry, selected panel/sensor/pack data and camera mechanism remain required evidence.

## Phase 2 additions and current online references

- [TI TPS22919 load-switch pinout, QOD resistor options and protection](tps22919.pdf) | [Official URL](https://www.ti.com/lit/ds/symlink/tps22919.pdf); SHA-256 `743c59b01fb0891d2d0f1faba779161cd2d2b6c18edf68e6d5b3279016240c84`
- [Diodes DMP2035U PMOS pin map, source/drain/body diode and low gate drive](dmp2035u.pdf) | [Official URL](https://www.diodes.com/datasheet/download/DMP2035U.pdf); SHA-256 `8e34ec7fd49f1c2fdb94b1df5a1335e1cbf723899e0426a2cfc7b61d81246722`
- [HOTHMI TFT-H035B22 family, Rev0-1 dated 2026-06-11; V3-1/V3-2 touch drawings disagree in arrangement and LED current](hothmi-st7701s.pdf) | [Official URL](https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf); SHA-256 `36dc72bba3bc11280e9253a3383940a7a810640202af85eb61f84d1b36d19b5a`
- [HOTHMI TFT-H035A27HVTST4C20 single-page drawing, V0-1](hothmi-st7365p.pdf) | [Official URL](https://www.hothmi.com/wp-content/uploads/2026/07/3.5-inch-Touch-TFT-Display-ST7365P-MIPI-DSI.pdf); SHA-256 `2a1cc499347ef17474afd3995af96fec78c2856ffc493ad14ba3a56db3b108e1`

Referenced online, not vendored because direct download returned HTTP403:

- [Focus E35GH-I-MW800-CB specification](https://focuslcds.com/wp-content/uploads/2025/09/E35GH-I-MW800-CB_Spec.pdf): 15-page manufacturer PDF read through browser tool; panel mechanics, LED and TFT/touch pinouts. [Product/sample listing](https://focuslcds.com/product/e35gh-i-mw800-cb/) observed $45.24 and 9 units.
- [Nexperia 2N7002](https://assets.nexperia.com/documents/data-sheet/2N7002.pdf): browser-readable official PDF, G1/S2/D3; low-current gate-pull application, not a power-load switch.
- [Littelfuse 451/453 data](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1): 2.5A code02.5, nominal cold resistance28.6mohm, fault/time-current/derating data.

Additional primary references:

- [Espressif ST7701 component v2.0.3](https://components.espressif.com/components/espressif/esp_lcd_st7701/versions/2.0.3/readme): P4 MIPI-DSI support; panel-specific settings still required.
- [Espressif P4 DSI guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/lcd/dsi_lcd.html): configurable lane count, 2.5V MIPI PHY supply setup.
- [HOTHMI ST7701 sample listing](https://www.hothmi.com/product/3-5-inch-sunlight-readable-tft-mipi-st7701s/): $26 capacitive option at 1-9 quantity, not the $18 non-touch option.
- [HOTHMI ST7365P sample listing](https://www.hothmi.com/product/3-5-inch-touch-tft-display-st7365p-mipi-dsi/): $17 sample, listed in stock.

Prices/availability were checked 2026-10-19, no purchases made. Manufacturer family drawings are evidence, not permission to merge conflicting variants. The raw module packaging drawing and current module sample remain missing.

## Phase 3 landscape evidence

[HOTHMI TFT-H028A16QVIST4C10 V2-1,2025-07-07](hothmi-h028a16.pdf) | [Official PDF](https://www.hothmi.com/wp-content/uploads/2026/06/2.8-inch-IPS-TFT-Display-SPI-240x320-ST7789.pdf). SHA-256 `e44f719f80e5a637adbe7856e0b098b532bda51f521c49171fa65d89a1310d45`. Reviewed exact TFT/CTP/AA dimensions, tails and contact geometry; vendor bend radius absent. Mechanical prototype candidate only. Prior3.5-inch drawings were re-read in LANDSCAPE; no similar-model dimensions substituted. Focus official PDF remains browser-readable but not downloaded (HTTP403). See display-selection.md for smaller-panel screening sources, documentation gaps and vendor P4 driver evidence.

## Phase 4 display reset evidence

Current display recommendation and qualification limits are in [display selection](../docs/display-selection.md). Minimum diagonal is3.5in. Local HOTHMI family PDF page5 identifies the exact8N20 no-touch model; do not substitute another family suffix.

- `waveshare-module-size.webp`: [official dimension image](https://docs.waveshare.net/assets/images/ESP32-P4-Module-size-932093ff630dc3cadb2794abb4186aad.webp),25x25mm,3.30mm nominal overall module height; no height tolerance established.
- `tailorpixels-tth288bvs-02c.pdf`: historical2.8in investigation, superseded by hard minimum3.5in. Not a current recommendation.
- `chinasunyee-ue028vg-rb25-l016a-reference.pdf`: historical similar-part reference; not an exact datasheet for any selected panel. Do not transfer its dimensions/pinout to a different ordering code.
- `panasonic-evp0a.pdf`: preliminary switch-family reference; no switch stack approved.

Downloaded references remain manufacturer-owned. Focus specification was web-readable but local download blocked; see its direct link in finalists rather than an invented local file.

waveshare-module-size.webp: SHA256 `18912ffbaa52ed80ac67313498e9afb7a9b84b6fd8d99cc678eb5740555e2245`

tailorpixels-tth288bvs-02c.pdf: SHA256 `7a6d4d64856ec57e204c3ee5bc54640e6e29961ae66b21d1e7e61dc4a9eefe19`

chinasunyee-ue028vg-rb25-l016a-reference.pdf: SHA256 `f92f6d5d86b039fcae9531ab14750fbfc9daa1de179a4bdcac7de6c7988af24f`

panasonic-evp0a.pdf: SHA256 `c8aa2a3641f853c8e53561278b75d3d0adcc1a36a4b84529dec71d0b83f5ee65`
