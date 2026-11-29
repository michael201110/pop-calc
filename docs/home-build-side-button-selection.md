# Home-build side button selection

**Production update, 26 October 2026:** the verified Omron circuit is now integrated as SW54/R86/R87/C48 on GPIO36/module pad63. Full-hierarchy native before/after checks preserve every other existing pin assignment; default and expanded ERC each remain 0 errors / 133 warnings. Recovery and evidence: `D:/popcalc-offload/gpio36-b3u-production-integration-20261026/`. Candidate wording below describes the earlier isolated review. The PCB and Fusion model remain unchanged; physical fit and firmware debounce/wake operation are still pending.

## Preferred part

Use **Omron B3U-3000P** as the side-actuated SMT momentary switch candidate for the GPIO36/module-pad-63 sleep/wake request. Omron's B3U datasheet lists the exact no-ground, no-boss side-actuated variant and provides its terminal diagram, recommended PCB pads and body dimensions. The only electrical terminals are SPST-NO pins 1 and 2. The manufacturer diagram numbers pin 2 on the left and pin 1 on the right in top view.

The B3U family rating table lists 1–50 mA at 3–12 VDC and a 10 µA at 1 VDC minimum applicable load (reference value) across the top- and side-actuated columns. The isolated review uses a 2.2 kΩ pull-up and 330 Ω series resistor, both 1%, so the GPIO36 contact carries about 1.17–1.40 mA over a 3.0–3.5055 V supply range, within the published rated-load range. The pressed node is 0.128–0.133 of the rail, below a 0.25 × VDDIO low-level threshold screen. The 100 nF capacitor's initial-charge current through the pull-up is at most 1.61 mA. Contact resistance is 100 mΩ maximum (initial value), bounce is 5 ms maximum and the side-actuated life is 100,000 operations minimum. It is unsealed, IP40, and cannot be washed.

Connect pin 1 to GPIO36 and pin 2 to GND, or reverse the two: the contact is non-polarized. Keep the switch released during joint-download reset strapping with GPIO35 LOW. GPIO36 remains a Light-sleep request/wake input only; make no Deep-sleep or hard-off wake claim. Keep the separate internal service-OFF switch. This is a component candidate, not production schematic integration, footprint adoption, mechanical qualification or PCB/Fusion authorization.

## Source-aligned isolated footprint

The isolated candidate package and its source comparison are in [the B3U-3000P proposal folder](../hardware/rev1/proposals/phase27-side-button/b3u-3000p-candidate/README.md). Omron's top-view connection drawing labels the left contact pin 2 and the right contact pin 1. The KiCad stock `SW_SPST_B3U-3000P` file places pad 1 on the left and pad 2 on the right. Since the stock part is a symmetric, non-polarized SPST switch, it is electrically usable; the isolated candidate footprint swaps those pad numbers to follow Omron's diagram exactly. For the exact nominal manufacturer geometry, the outside-span and inner-gap dimensions imply (4.2 − 2.6) / 2 = 0.8 mm pad width; the candidate uses 0.8 × 1.7 mm pads at centres ±1.7 mm. The stock 0.9 mm width reaches the datasheet's ±0.1 mm tolerance limits and is not used as the nominal pattern.

The electrical review passives are Yageo `RC0603FR-072K2L` (2.2 kΩ, 1%) and `RC0603FR-07330RL` (330 Ω, 1%). The reset RC screen with the existing 100 nF capacitor gives 0.218–0.222 ms nominal time constant; its 3 ms response is not a reset/strap qualification. Verify the actual module rail, GPIO leakage, and threshold limits before adopting these values.

The family envelope is 1.2 × 3.0 × 2.5 mm (H × W × D); the side-actuated model drawing additionally shows a 3.2 mm actuator-side dimension and the 1.95 mm profile datum. This differs from the 1.105 mm EVPAT board mounting height and the existing Fusion EVPAT actuator datum. The two-pad top-mount pattern needs no PCB-edge notch. The button actuator, board edge and case geometry need a fresh reach/clearance check. The part is tiny; Omron's cited datasheet gives no hand-solder profile, so use fine-tip or hot-air equipment with magnification and treat manual rework as a prototype operation. No geometry or shared library files were changed.

## Home-build sourcing snapshot

Checked 26 October 2026. Distributor inventory and prices can change; confirm the live checkout before ordering.

- [DigiKey UK — Omron B3U-3000P](https://www.digikey.co.uk/en/products/detail/omron-electronics-inc-emc-div/B3U-3000P/1534340): **27,813 in stock**, **£0.88 each** at quantity 1 (before VAT), shown in the indexed UK listing. Cut-tape/Digi-Reel incurs a £4.50 reeling fee.
- [Newark UK — Omron B3U-3000P, cut tape](https://www.newark.com/omron-electronic-components/b3u-3000p/tactile-switch-side-actuated-smd/dp/34M5297): indexed listing reported **2,246 in UK stock**; the page displayed US-dollar pricing, so use DigiKey for the direct GBP quote and verify the live page.

No parts were purchased.

## Primary sources

- [Omron B3U datasheet PDF](https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf) — model list, B3U ratings, side-actuated dimensions, terminal arrangement and PCB pad dimensions (especially pages 1 and 3).
- [Omron B3U product page](https://components.omron.com/sg-en/products/switches/B3U) — in-production model list and manufacturer product information.
- [KiCad official Button_Switch_SMD footprint library listing](https://kicad.github.io/footprints/Button_Switch_SMD.html) — confirms `SW_SPST_B3U-3000P` is a standard library footprint.
- [KiCad stock footprint source](https://raw.githubusercontent.com/KiCad/Buttons_Switches_SMD.pretty/master/SW_SPST_B3U-3000P.kicad_mod) — source pad sizes and numbering compared in the isolated proposal.
- [DigiKey UK product listing](https://www.digikey.co.uk/en/products/detail/omron-electronics-inc-emc-div/B3U-3000P/1534340) — current UK stock and price snapshot.
