# Portable build: battery, camera and printed shell

This document separates the work that can be specified from the workstation from the fit and electrical checks that need real parts. The mainboard can be commissioned on a fixture while the moving cable and battery are being resolved; do not make a fabricated motherboard dependent on an unqualified moving ribbon or battery.

## Battery and harness

The active V7 cloud V24 battery model is a **63.5 × 81 × 3.1 mm** maximum-finished pack envelope, not an installed battery. **Chosen pack (13 December 2026): [LiPol LP286380 2000 mAh protected 1S pack](https://www.lipolbattery.com/LiPo-Battery-Datahseet/LiPo_Battery_LP286380_3.7V_2000mAh.pdf)**, sample-ordered direct from LiPol (MOQ 5) with the factory options below. Its drawing permits 3.1 mm maximum thickness (including the stated thickness tolerance); the published maximum continuous discharge is 2 A, charge current 1 A. The standard configuration uses a 10 kΩ B3380 thermistor and a JST SH plug — neither is accepted as-is (see harness and temperature rows). It is **not a drop-in qualified pack** until the fit dummy, harness fit, TS trip and load-current checks pass.

| Property | Required for this build |
|---|---|
| Chemistry | 1-cell 3.7 V nominal, 4.2 V charging, integrated protection; not a higher-charge-voltage pack |
| Size | Supplier maximum finished size including protection board, insulation, leads and manufacturer-required expansion allowance; verify actual case volume, with no compression |
| Current | Verify real battery-path current and peaks at low cell voltage, regulator efficiency, wiring and connector derating; 2 A rated pack is not yet sufficient evidence for all simultaneous loads |
| Connector | J2 **BM03B-ADHKS-GAN-ETB(LF)(SN)**. Have a supplier make the matching keyed harness, with AWG 26 contacts/housing per the [JST ADH series drawing](https://www.jst.com/wp-content/uploads/2025/06/eADH.pdf). Standard SH is not the ADH mating connector. |
| Electrical contact map | J2 pin 1 = pack positive through F1; pin 2 = GND/pack negative; pin 3 = PACK_NTC (to U2 TS). Confirm actual housing mating view and DMM continuity; wire color is not a pinout. |
| Temperature | Confirm a thermistor resistance curve and installed thermal contact that suspend charging outside the pack's permitted temperatures; verify open/short response. |

The LP286380 nominal 2.8 mm drawing does not guarantee fit. Before buying a thin pack, print the 3.1 mm fit dummy and the 3.6 mm clearance study from `hardware/tools/generate_fit_gauges.py`. The latter is a space-reserve check, **not** a universal swelling allowance. Fit the unpowered mock assembly with a real mating connector and wire routing; never force a lithium pouch into a tight compartment or use an uninsulated conductive test piece.

Chosen-pack order specification (LP286380, direct from LiPol): factory-terminated **JST ADHR-03V-H** harness (mates the board's BM03B-ADHKS-GAN-ETB header; SADH-002G-P0.2 contacts, AWG26, rated 3 A/contact) with pinout 1 = pack+, 2 = pack−, 3 = NTC and slim strain relief (no bulky overmold — lead envelope clearance at J2 is ~0.015 mm nominal); thermistor changed from standard B3380 to a B4500-class part (e.g. 8.2 kΩ at 25 °C) with the supplier's actual R-T curve meeting the TS window below; supplier-certified maximum finished dimensions including PCM, tape, leads and expansion allowance; PCM threshold certificate and IEC 62133 / UN38.3 documents. Sample an unpowered dummy harness/pack first and fit it with the real connector before ordering live packs. If max-tolerance samples foul the 63.5 mm width, fall back to LP286080 (60 mm wide, same thickness/capacity class). Do not accept the Enix-listed LP286380 (1600 mAh) without reconciling it against the LiPol datasheet.

### Charging window and power budget

The fitted BQ24074 uses R2 = 1.8 kΩ (±1%, Basic-library substitution from 2026-12-12; formerly 1.78 kΩ, charge current −1.1% to approx 0.49 A) for charge current and R1 = 3.6 kΩ for input current programming (see the startup revision for the ILIM strap). The [TI BQ24074 electrical characteristics](https://www.ti.com/lit/ds/symlink/bq24074.pdf) give a typical nominal programmed charge current of 0.50 A (approximately 0.443–0.554 A using the specified factor and resistor limits, before thermal/current limiting); default USB input mode is restricted by the board's EN1/EN2 bias and must be verified. ITERM open selects the device's default termination behavior. JP1 stays open for bench testing.

There is a real pack/charger mismatch to resolve: the standard B3380 pack is specified for charging from 0 °C to 45 °C, while the BQ24074's TS window depends on resistance and has relatively broad trip-point tolerances. With the TI bias and threshold bounds, a pack intended to inhibit charge by 45 °C and by 0 °C must conservatively meet **R_TS(45 °C) ≤ 3.46 kΩ** and **R_TS(0 °C) ≥ 30.56 kΩ** including all tolerances. These are screening constraints, not an NTC part specification. A simple B3380 model does not meet both. Obtain the packaged thermistor's complete actual R-T data or select a qualified pack/temperature protection solution, then measure the trip points using a resistance fixture and confirm thermal behavior. Do not substitute a fixed resistor to defeat temperature sensing. Do not enable charging until the temperature, current, harness, protection and enclosure checks pass.

At low cell voltage the battery current can be larger than the 3.3 V output current. For example, 2 A at 3.3 V would require roughly 2.67 A at 2.9 V with 85% assumed conversion efficiency, even before separate SYS_RAW loads. Measure the real display, camera, speaker, radio and motor load usage; choose the battery rating or a power budget accordingly. The motor and backlight/audio may need the qualified regulator/SYS_RAW setup rather than the direct J3 bench supply.

## Camera interconnect and mechanism

The camera stays the Waveshare RPi FPC Camera (B), SKU 20869; keep the factory module and short tail. [J60](camera-j60.md) is a 0.5 mm rear-flip dual-contact socket. The motor wires have dedicated MP1/MP2 lands. Neither moving ribbon nor motor wire should load a solder joint. The socket for the factory tongue is now mounted on the rolling FPC. Omit the separate carrier PCB and both HFW sockets.

Use the [V72 interconnect dimensions and limits](camera-j60.md). The old solder-tail path and bridge are obsolete.

### What to request from a flex supplier

1. Request the two-layer rolling extension with a 0.50 mm tongue and a factory-assembled 1 mm socket on the reinforced end. Confirm switched power at camera pin 12 via flex column 4. The motherboard J60 pin 12 is ground.
2. Request endurance and impedance data for the 4.10 mm rolling neck and 2.168 mm neutral radius. Keep vias, plating and stiffener ends out of the moving bend.
3. Controlled 100 Ω differential camera clock/two data pairs, actual signal/return geometry and electrical test evidence, no signal polarity swap. Report contact resistance, DC power drop, insulation and continuity for samples.
4. Quote a small sample quantity with delivered cost and documented dynamic qualification. A generic stock ribbon with matching pitch or a generic multilayer flex is not equivalent. For example, [JLCPCB's flex design guide](https://jlcpcb.com/blog/fpc-thickness-guide) discusses substantially larger repeated-flex bend ratios than static folds. If the vendor cannot rate the exact construction for the installed radius, widen the local cable corridor or use another qualified interconnect; do not force the current cable geometry.

Start with a stationary camera (motor disconnected) to prove real CSI frames and control-bus continuity. Only then hand-cycle the closed-case geometry with actual glass and clamps, followed by controlled powered motion with the validated current-limited motor fixture. Measure Hall transitions, verify both ends before arming the firmware, check cable/lead wear, and test live capture while moving before approving the portable build. A stationary camera is a useful first motherboard milestone, not proof of the pop-up mechanism.

## Home-print starting point

Open **pop!calc V7 - Complete Parametric Calculator** in Autodesk Fusion's Admin Project; this is the sole working calculator CAD document. The print coupons in the dated local fit kit are separate prototypes: earlier key/end-cap/coupler fit specimens and new inert pack gauges and flex contact-radius mandrels. They let a Neptune 4 with a calibrated 0.2 mm nozzle evaluate fits without spending a long print on a full shell. Use millimetres, measure the actual printed dimensions, and adjust clearances from the fit results; slice on your own machine using the correct printer, material and nozzle. Do not use an unverified G-code file or place real battery cells against mandrels. The legacy circular key coupons do not qualify a capsule-shaped key.

The design calls for the actual Focus panel, 49 key mechanisms/retainers, sleeve and end caps, clear exam LED light guide, speaker and seal, motor, guide rods, screw, drive insert, camera cover, magnet and retained cable routing. Verify exact motor/stall current, actual hardware sizes and the speaker envelope before procurement. Those physical measurements, final assembly sequence, fastening and real key protrusion/operation remain to be confirmed; the source CAD and review kit are not a released as-printed assembly.

## 11 December native V12 follow-up

Actual Fusion temporary solid checks found no overlaps for 63.5 × 81 mm packs at 2.8, 3.1, 3.4 or 3.6 mm thickness; nominal rear reserve is 1.10, 0.80, 0.50 or 0.30 mm respectively. A 65 mm wide 3.1 mm pack intersects the guide by 28.31 mm³. The existing three AWG26 lead envelopes clear the sleeve and board by 0.41 mm but each has only 0.015 mm to J2 and its mating connector. Obtain the real custom harness and tolerance proof; no pack approved yet.

Native Fusion V12 corrects a non-manifold tangent edge at the upper arrow collar by a local +0.12 mm diameter allowance without changing the key opening or cap shape. All 129 sketches are fully constrained; all 49 keycaps now have the PETG design material. Thirty-one native STL meshes were checked; 22 distinct printable mesh types (157 physical parts) individually sliced successfully with the 0.2 mm audit profile, including the corrected sleeve. Camera supports, acrylic and optical surround are reference-only; the six coupler support bodies remain disconnected and need a connected holder and strain relief. See [prototype procurement](prototype-procurement.md) for the exact review parts and supplier request constraints.

## Historical V24 fit study (superseded for the camera flex)

The single editable cloud model now has 175/175 fully constrained sketches, 128 visible timeline items with named groups and 49 entirely native cap/actuator/retainer mechanisms. Smooth 0.70 mm key crowns, correct OK centre, tactile 5, flat digit artwork, rounded black optical surround, closed side wall. The obsolete Rev1 PCB and floating supports were removed without changing any active visible geometry.

The actual camera cap has integrated shelves, end stops, anti-lift tabs and guard, raised X12.6/31.2 at Z2.15 guide alignment (2.24 mm sliding bores, metal Ø2 ×18 mm left and ×16 mm right rods), short MP1/MP2 insulated lead routes and a native rolling flex envelope bonded only at the fixed stiffener/bridge. Rigid body test passed all 17 positions 0–8 mm, no unintended intersections. The updated 30.865 mm nominal rolling route and all new support geometry pass the 17-pose inflated envelope screen. Actual FPC life/impedance/contact pin order and mechanical motion still require supplier and physical validation.

The maximum 3.1 mm battery envelope moved -4 mm along Y; the native body clears both sleeve entrance sweeps. Three connected insulated wires now have modeled installation lengths 49.2/47.2/45.1 mm and 0.32 mm adjacent spacing. Factory lead routing uses the documented J2 pin order. The old external battery access hole was removed. A rigid wire bundle cannot slide past the top screw anchor without flexing, so qualify staged flexible top-end entry using a real unpowered harness and the 17 mm top service test coupon before specifying any live pack. The long-service route and final case have no unintended overlaps. The battery remains a procurement candidate; JP1 stays open.

Current printable kit: 23 unique part STLs (158 installed pieces), five optical/supplier references, inert gauges. All 28 part/reference meshes pass closed-edge QA; 23 part types and current top service coupon slice with the 0.2 mm audit profile. Use V24 only; earlier trial cap/rod and key geometries are superseded. No physical tests performed.
