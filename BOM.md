# pop!calc prototype BOM

One complete battery-powered prototype, Rev2 Direct **JST-PH** mainboard + **Y30** camera adapter. Quantities below are for one calculator unless marked as an order minimum. A chosen part is a design choice, not a stock, fit, or purchase confirmation. **The complete order is on hold. Battery selection is provisional pending fit and safety qualification and no delivered total is confirmed.**

## Chosen parts

| Part | Qty | Current selection / action |
|---|---:|---|
| Mainboard PCBA | 1 used; quote 2 assembled | [Rev2 Direct JST-PH](hardware/popcalc.kicad_pro), 1.0 mm, 4 layers, leaded HASL, top-side Economic assembly, no paid impedance control. Get a fresh quote and placement preview. Do not order old ADH/Y29. Fit U1 and the exact J2 header by hand for the fallback quote; exclude both from machine placements and the corresponding stencil apertures. |
| Mainboard J2 header | 1 | [JST S2B-PH-SM4-TB(LF)(SN)](https://www.digikey.co.uk/en/products/detail/jst-sales-america-inc/S2B-PH-SM4-TB/926655), JLC C295747. Last JLC stock check was unavailable; recheck or use the exact hand-fit part. |
| Battery (selected, qualification pending) | 1 | [Liter Energy / BIHUADE 306090](https://www.bihuade.com/products/306090-37v-3000mah-liter-energy-battery-lithium-polymer-battery-with-plate-for-gps-tablet-computer-digital-products). Selected candidate: protected 1S LiPo, advertised 3.7 V / 4.20 V charge, 3000 mAh, nominal 90 × 60 × 3 mm, supplied without connector; listed US$5.09 before shipping/tax. Confirm maximum finished thickness ≤3.1 mm including protection/wrap, discharge rating, lead exit and supplier delivery before ordering. No in-case charging until independently qualified. |
| Battery connector housing | 1 | [JST PHR-2](https://www.digikey.co.uk/en/products/detail/jst-sales-america-inc/PHR-2/608607). Genuine 2-position 2.0 mm-pitch mating receptacle; fit with two pre-crimped 24 AWG leads. Prefer supplier-terminated pack; have a competent technician terminate the protected pack leads if supplied bare. Verify pin 1 positive, polarity and strain relief before connection; do not modify pouch or protection circuit. |
| Battery connector pre-crimped leads | 2 | [JST ASPHSPH24K51](https://www.digikey.co.uk/en/products/detail/jst-sales-america-inc/ASPHSPH24K51/6009457). 24 AWG, 50.8 mm pre-crimped PH contact lead. Two leads to populate the PHR-2 housing. Verify connector assembly, polarity, insulation and routing. |
| Camera adapter PCBA | 1 used; prior quote 2 assembled | [Y30 rigid adapter](hardware/camera-interconnect/camera-flex/camera-flex.kicad_pro), 0.8 mm, 2 layers, 1 oz, leaded HASL, top-side Economic. Both sockets fitted: [J1 C52722651](https://jlcpcb.com/partdetail/C52722651) and [J2 C49166884](https://jlcpcb.com/partdetail/C49166884). Do not order the old bare Y27 or custom flex. |
| ESP32 module (U1) | 1 | [Waveshare ESP32-P4-Module SKU 28101](https://www.waveshare.com/esp32-p4-module.htm), 16 MB, 25 × 25 mm, 88 pads. Verify the actual silicon revision (v3.1 or later in the v3 series for the current target) before flashing. |
| RF antenna | 1 | [Molex 1461530100](https://www.digikey.co.uk/en/products/detail/molex/1461530100/5455886). Molex 1461530100; 2.4/5 GHz balanced adhesive flex antenna, radiator 34.9 × 9 × 0.1 mm, 100 mm coax, U.FL/I-PEX MHF1 plug mating with carrier J59. Verify actual module RF link population, carrier RF feed, installed clearance from battery/metalwork, cable bend and RF performance before enabling wireless; listed indicative £2.33 incl. VAT, confirm quote. |
| Camera | 1 | [Waveshare RPi FPC Camera (B), SKU 20869, OV5647](https://www.waveshare.com/rpi-fpc-camera-b.htm); retain its factory tail. |
| Camera ribbon | 1 | [GCT 05-15-D-0030-A-4-06-4-T](https://www.digikey.co.uk/en/products/detail/gct/05-15-D-0030-A-4-06-4-T/21266800), 30 mm, 15-way, 0.5 mm pitch, opposite-face contacts. |
| LCD | 1 | [Focus E30RA-I-MS550-N](https://www.digikey.co.uk/en/products/detail/focus-lcds/E30RA-I-MS550-N/28144101), non-touch. Check Marketplace delivery separately. |
| Speaker | 1 | [Ole Wolff OWS-091630W50A-8](https://www.digikey.co.uk/en/products/detail/ole-wolff-electronics-inc/OWS-091630W50A-8/17636881), 8 Ω, wired. Check cradle, exit and grille seal; no handmade contacts or extra board. |
| Speaker harness | 1 housing + 2 leads | [JST SHR-02V-S-B](https://www.digikey.co.uk/en/products/detail/jst-sales-america-inc/SHR-02V-S-B/759866) and [ASSHSSH28K51](https://www.digikey.co.uk/en/products/detail/jst-sales-america-inc/ASSHSSH28K51/6009451) pre-crimped leads; allow space for insulated splices and strain relief. |
| JP3 shunt | 1 | Sullins QPC02SXGN-RC. Verify fit and actual current. |
| Camera lift motor | 1 installed | [NFP-609-26.45-0675](https://nfpshop.com/product/6mm-mini-dc-gear-motor-17mm-type-model-nfp609-26-45-0675-standard-shaft), 3 V, standard POM D-shaft. Verify lead length, fit and measured current; a spare is optional. |
| Lift guides and drive | 2 pins; 1 screw; 1 insert | Straight Ø2 × 16 mm guide pins; standard M2 × 0.4 × 14 mm pan-head screw; M2 heat-set insert 4 mm long, approx. 3.5 mm OD, verify on a printed coupon. |
| Case screws | 4 | M1.6 × 6 mm, 90° countersunk, approximately Ø3 mm head. Confirm actual seat and tool access. |
| Hall magnet | 1 | Ø3 × 1 mm, axially magnetised N52. Verify polarity, retention and both endpoints with speaker installed. |
| Printed assembly | 1 set | PLA+ for shell, end caps, keycaps/stems and mechanism; 95A TPU for 49 key retainers and the side wake button. Fusion: **pop!calc V7 – Complete Parametric Calculator**, v86 baseline; [PH sleeve meshes are fit-trial only](hardware/mechanical/ph-fit-trial/README.md). |
| Optical pieces | 1 each | Clear PMMA camera window 7.9 × 9.9 × 0.5 mm, clear light pipe 1.75 × 1.75 × 6.52 mm, original opaque black LCD trim. No visible silver frame. |

Use the [mainboard assembly part map](hardware/tools/assembly-sourcing-review.csv) and the KiCad projects for board-level component values, placement, and manufacturer part numbers. Items already included in PCBA are not separate purchases. Verify live allocation and supplier charges for the final cart.

## Yet to qualify

| Decision | Required |
|---|---|
| Manufacturing and delivered total | Fresh quote for the JST-PH mainboard, actual selected quantities, destination shipping and tax. Prior Y29 price does not quote this board. Check required tools/consumables already on hand before buying. |

## Before ordering and powering

- [Mainboard checks](hardware/README.md) and [firmware bring-up](firmware/docs/home-bring-up.md) are separate from this purchasing list. Native checks do not establish charger, assembly, or physical fit.
- Dry-fit the LCD from the camera end. Keep the original black bezel, check J61 latch access and ribbon slack before applying adhesive, then fit the carriage and check the complete 8 mm travel. Verify the [15-pin camera continuity map](hardware/camera-interconnect/pin-map.csv) unpowered. Camera-side J2 pin 12 goes to host J60 pin 4 (NC), not to host pin 12 (ground). Verify actual sensor clock and stationary image before moving it.
- Qualify the motor separately on a current-limited 3 V setup; its listed stall current is close to the board regulator rating. Test the Hall endpoints with the actual speaker and mechanism fitted before automatic motion.
- Start bench bring-up with current-limited USB and the battery **disconnected**. Battery operation is required for the finished prototype, but this revision does **not** qualify in-case USB charging. Keep the pack disconnected whenever USB is applied until independent charge-disable behaviour is verified.
