> Phase19B current authority: electrical audit (archive reference `phase19b-electrical-audit.md`), power (archive reference `phase19b-power-verification.md`), interfaces (archive reference `phase19b-interfaces.md`), [tracker](component-selection.md). Historical findings below are retained; current ERC0/150,189 assigned /11 unassigned footprints. J5/L1 now have reviewed lands; camera114992267 is a replacement sensor without its carrier. Physical qualification remains open.

# Processing module qualification — Phase 6

Intended module class: **Waveshare ESP32-P4-Module,SKU28101**,base16MB flash and32MB in-package PSRAM. Do not confuse32MB flash option SKU32604 with32MB PSRAM. U variants35057/35058 have a different antenna offering and must not be substituted without their own review. [Current manufacturer documentation](https://docs.waveshare.net/ESP32-P4-Module/).

## Revision discrepancy

The saved schematic `datasheets/module-schematic-v1.1.pdf` identifiesESP32-P4NRW32; the newly retrieved official schematic still titledV1.1 identifiesESP32-P4NRW32X. It is saved separately as `validation/phase6/module-schematic-current.pdf`,SHA256`c70f333aae15eb52e0f96cc926aa38621a3ec3bc7226943a5b778d2026e9a5be`. Do not overwrite the historical source or borrow400MHz/new-silicon limits for an uninspected legacy module. Inspect actual part marking,boot chip revision,flash capacity and PSRAM before selecting the IDF target/revision settings and approving electrical limits.

## 88-pad external audit

`validation/phase6/vendor-pin-table.json` records all88 current vendor rows and explicit aliases:ESP_EN=CHIP_PU,ESP_LDO_VO4=VFB_VO4,USB_DM=DM,USB_DP=DP. Every row matches `module-pin-map.csv`; the exported KiCad netlist retains the reviewed assignments and deliberate isolated NCs. Distinguish pad48/49 HSUSB from pad50/51 GPIO24/25 serial/JTAG FSUSB. DSI pads34–39 and CSI41–46 each expose two data lanes plus clock; polarity is mapped by name,not connector position.

Internal reservations remain:GPIO0/1 crystal;GPIO6 C6 handshake;GPIO14–19 C6SDIO;GPIO54 C6 CHIP_PU. Current PDF confirms SDIO DATA0–3 on14–17,CLK18,CMD19;C6 reset has onboard10k/1uF and UART TX still includes499ohm. Preserve these nets. GPIO34–38 straps are not general spare pins;GPIO35 boot service is deliberate. Current PDF has onboardGPIO36 boot-enable pullup. Confirm actual older lot before relying on it. Do not add a competing reset driver onGPIO54.

**Important voltage-domain gate:** manufacturer table/current schematic putGPIO39–48 in the ESP_LDO_VO4-controlled domain,described as1.8V default. This includes SD39–44 and charger/display controls45–47. The earlier blanket3.3V GPIO assumption is insufficient. Firmware must configure/verify the intended domain and off/reset behavior before driving external3.3V interfaces; no SD pullups may back-power an unconfigured domain. BQ/TPS22919 control thresholds and load-switch default pulldowns require verification at reset and rail collapse. Module pad66 is an LDO output,not a3.3V supply input. Pad84 LP VBAT is tied to regulated3.3V in this design; never connect raw4.2V pack voltage to it.

## Manufacturer footprint and STEP

[Official resource page](https://docs.waveshare.net/ESP32-P4-Module/Resources-And-Documents/) now supplies retrievable ZIPs. The land pattern archive SHA256 is`dd071245e4c0392285ad7ee869b2c3ca06624704d5033f4b1fce07db98c4fcde`;3D archive`ba5ebd773ee447c2ec075542579e1ecccb8b6da05ec5bcfa7bd4fb27feaf2604`. Original DXF/DWG/STP and pinout image are retained in `validation/phase6/manufacturer/`.

The DXF has explicit mm units and88 TopLayer lands plus matching paste/mask solids. Body25.00x25.00;lands1.50x0.70;pitch1.00;first centre2.00 from corner;land extent26.50 across opposite sides. Geometry comes from actual SOLIDs,not a screenshot. The official top-view image establishes numbering:1–22 left downward,23–44 bottom left-to-right,45–66 right upward,67–88 top right-to-left. `qualify_module.py` verifies dimensions and exports `module-land-pads.csv` plus the native `popcalc:Waveshare_ESP32-P4_Module_88P_25x25` footprint. KiCad loads it with88 unique pad numbers. The footprint is assigned consistently to all3 U1 units; this is a geometry decision,not a silicon variant substitution.

Official STP is valid with282 solids and bounds approximately25x25x3.30028mm (z−0.8000 to+2.50028). That includes the module PCB; do not add0.8mm twice. Solder standoff,package tolerances,underside/antenna-connector options and paste process remain unverified. The Phase5 3.5mm module height allocation is conservative geometry,not a supplier maximum. For a back-mounted PCB,flip the native footprint correctly and validate pin1 orientation; do not mirror pad numbers by hand. No unverified3D alignment transform is embedded in the footprint.

RF remains external-feed pad2/default0R selection versus IPEX. C6 is onboard and shares supply with P4; no independently switchable radio supply is exposed. Exact antenna,matching,coax,keepout and metal-sleeve window remain open. Boot/programming tests must include P4 FSUSB,BOOT/RESET,C6 UART/BOOT and P4-mediated C6 reset. Memory testing must detect actual32MB PSRAM and actual flash rather than merely trusting an SDK configuration.
