# Phase 27 USB-C connector candidate

## Centred-port native packaging study — 25 October 2026

Actual read-only Fusionv12 temporary-solid comparisons now resolve the earlier bounding-box uncertainty. `Phase27Prototype/scripts/audit_centered_usb.py` evaluates three positions of the existing rectangular body/plug reservations against103 modeled physical bodies (618pairs), leaving persistent geometry/parameters/PCB unchanged. Exact results: `D:/popcalc-offload/phase27-quilter-sync/centered-usb-native.json`.

| Trial | Connector body versus battery/retention | Remaining limitation |
|---|---|---|
| CurrentX74.5,faceY177.5 | No body collision in modeled scope | Full rectangular plug reservation overlaps front shell7.69392mm³, rear shell1.48188mm³ and substrate3.236625mm³ |
| CentredX47.5,sameY | Body overlaps bottom-retention solid19.38192mm³;0.15mm to nominal battery | Requires retention or port packaging change, not battery compression |
| CentredX47.5,faceY178.9 (+1.4mm outward) | No body/battery/retention overlap;0.35mm retention gap,1.55mm nominal battery gap | Body crosses existing shells0.35760/2.51214mm³; requires a relocated/reworked opening and connector-overhang/stake/land review. Full plug still intersects shells/substrate |

Thus a centred port is **not ruled out**. The outward study provides a concrete candidate that clears existing retention without moving the battery or changing the180×95×14 exterior. It has not been applied or qualified. Its1.4mm body overhang beyond the existing PCB edge requires manufacturer/fabricator/structural review and verification of every shell stake/land; do not letQuilter adopt it implicitly.

Subsequent native KiCad edge-support screen (`python hardware/tools/phase27_usb_edge.py`) checked all22 pad instances,20 numbered pads and6 holes/slots for each of the three positions. The centred+1.4mm candidate maps toX97.800/Y184.555mm,B.Cu180°. Its minimum numbered-pad bounding-box-to-outline gap is **0.300mm**, and minimum drill-edge-to-outline gap **0.500mm**. Current/same-depth candidates give1.700mm/1.900mm respectively. All features remain on the existing board nominally; the copper margin has only0.050mm headroom above the current0.250mm edge rule. No tolerance budget or fabricated-edge registration is approved. Drawing-derived recommended edge placement does not automatically authorize this body overhang, and internalJ1 hole-clearance violations remain unchanged. Full evidence: `D:/popcalc-offload/phase27-quilter-sync/usb-edge-screen.json` and command/log. No board was saved or modified.

The current off-centre body's nominal placement is clear, but the full plug reservation is **not collision-free**. Earlier native integration checked a selected nose band; that narrower check must not be used to assert whole-plug fit. These are conservative rectangular reservations, not an exact real plug model: overlaps are unresolved packaging requirements, not proof every compatible cable is impossible. Obtain a specific cable/plug geometry, verify insertion depth and shell contours, then correct the opening/clearance strategy inFusion. Do not cut the PCB or enlarge case openings simply to erase conservative-envelope overlap. No physical test or manufacturing tolerance qualification was performed.

## New PCB land-clearance finding — 25 October 2026

Latest read-only native v12 check confirms the current off-centre body envelope (centreX74.5mm,27mm right of bodycentre). This is the existing packaging candidate, not a new placement approval. Historical central placement had0.15mm nominal batteryYgap and overlap of conservative retention bounds; those bounds alone did not prove an exact central solid collision. A centred alternative would need an explicit packaging study rather than assuming it impossible. No battery/retention/port movement was made in this continuation.

The exact current coordinate proposal is **KiCadX124.800/Y183.155mm, B.Cu,180°**, derived through four native in-memory trials and the current saved PCB transform. The actual footprint edge line is3.675mm from its origin, not the nearby label's3.1mm. See review evidence (archive reference `phase27-quilter-review.md`). This match is to the existing rectangular reservation, not exact shell/plug solids. It does not close the imported substrateZ6.555 versus nominal mountingZ6.6mm datum difference or manufacturing tolerances. Neither canonicalPCB nor the staged reviewJ1 was moved.

The source-reconciled189-footprint review now includesJ1 and exposes four nativeDRC hole-clearance entries: A1/B12 and A12/B1 versus the two0.65mm locating holes. They are two physical land/hole regions, represented by four paired-contact identities. The stock land is consistent with the visually inspectedGCT B4 drawing: outer pads0.60×1.15mm atX±3.20, locator centresX±2.89, Yseparation1.075mm. KiCad's0.15mm corner radius gives nominal **0.194402718mm** copper-to-hole distance, reproducingDRC0.1944mm against the current0.25mm rule. Treating the manufacturer drawing's rectangular solder area without KiCad's corner rounding gives0.175099990mm, so do not claim the manufacturer guarantees a0.1944mm minimum.

The drawing's recommended-layout tolerance±0.05mm is not a fabricator drill-registration guarantee. Ask the selected fabricator to review the actualGCT land andNPTH process, including copper/drill registration and board stack. Owner approval of the connector did not approve a clearance exception. Any exception must be narrowly scoped and explicitly approved; do not shrink holes/pads or relax global rules. Moving/flippingJ1 leaves its internal spacing unchanged. TPS63070's0.15mm copper-to-copper requirement is a separate fabrication gate.

Read-only diagnostic `python hardware/tools/phase27_usb_clearance.py` verifies the current source/review/DRC hashes and exact installed stock land, then records four analytical measurements in `D:/popcalc-offload/phase27-quilter-sync/usb-hole-clearance.json`. Seven independent geometry boundary tests pass with `python hardware/tools/phase27_usb_clearance_test.py`. An initial expected sharp-corner check incorrectly ignored0.01mm horizontal offset; corrected it to the exact diagonal value before the successful run. No land, rule, schematic,PCB orFusion change. No physical qualification. The cached manufacturer drawing was visually inspected through thePDF skill; the live official URL was unavailable through the web tool this turn, so no refreshed revision/stock claim.

> **25 October 2026 update:** the owner approved **J1 connector only**. The exact GCT USB4105-GF-A value/MPN/datasheet and reviewed footprint are now in the production schematic and BOM. [Integration results](phase27-j1-integration.md) supersede the pending-assignment statements in the historical proposal below. PCB placement/routing and physical whole-port qualification remain open.

24 October 2026. **Recommendation for review, not a production assignment.** Propose **GCT USB4105-GF-A**, the unsuffixed 0.95 mm stake version, for J1. It implements the current USB2 device/sink contact map without changing GPIOs. Production J1 remains unassigned; no PCB or Fusion geometry changed.

The [GCT product page](https://gct.co/connector/usb4105), [official dimensional drawing](https://gct.co/files/drawings/usb4105.pdf), and [product specification](https://gct.co/files/specs/usb4105-spec.pdf) were inspected. The downloaded drawing is **B4, 18 December 2023**; the specification is **A3, 27 February 2023**. The drawing was rendered and visually checked. Do not substitute a different revision or the `-060`/`-120` stake suffix without rechecking it.

## Exact part and land

The connector is a horizontal, PCB-top-mounted USB2 Type-C receptacle with 16 electrical contacts, four through-hole shell stakes and two locating pegs. Body: **8.94 × 7.35 mm**, **3.31 mm above the mounting PCB**; mating axis **1.73 mm above PCB**. Unsuffixed stakes are **0.95 ±0.15 mm**, shorter than a 1.6 mm board: they do not protrude through the full substrate. Confirm solder/process and retention strength with the assembler. The drawing gives 5–20 N mating force; the port requires structural support, not reliance on signal solder alone.

Use the reviewed native library land:

`Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal`

Native KiCad loading verified 17 symbol-terminal identities, all signal-land X positions and sizes, four shell slots, and two 0.65 mm locator holes against the manufacturer-derived geometry. Paired A1/B12, A4/B9, A9/B4 and A12/B1 contacts share four physical solder lands; overlapping same-net pads are intentional. The recommended land view is from the **component side**. If placed on the physical rear/B.Cu face, let KiCad perform the flip; do not manually reverse the contact numbering. Mating direction follows the footprint's marked PCB edge. Actual placement is the user's responsibility.

## Connections retained

| Contacts | Existing net / function |
|---|---|
| A1, A12, B1, B12, SH | GND; existing shell policy retained for comparison |
| A4, A9, B4, B9 | USB_VBUS, existing BQ24074 input path |
| A5 / B5 | Separate CC1 / CC2, existing independent 5.1 kΩ Rd to GND |
| A6, B6 | USB_FS_DP → existing U3 channels1/6 → U1 pad51/GPIO25 |
| A7, B7 | USB_FS_DM → existing U3 channels3/4 → U1 pad50/GPIO24 |
| A8, B8 | Explicit NC; no alternate mode |

No routing is implied by the table: J1, U3 and U1 currently share these net names. Preserve a sensible physical protection path and paired-contact branch geometry during manual placement/routing. Connector 5 A/48 V capability authorises neither those system operating conditions nor PD/host use. CC/VBUS protection, chassis/shield bonding, USB source-current/suspend policy and input-power qualification remain separate existing gates. **JP1 remains open/unfitted; no battery charging enabled.**

## Existing Fusion reservation: conditional fit

The native-model baseline parameters reserve **10 ×4 mm**, centred at X47.5/Z8.7 mm. The nominal rear PCB mounting plane is Z6.6 mm; the imported STEP substrate's measured back is Z6.555 mm. Use the **nominal 1.6 mm substrate allocation**, not an unexplained substrate offset, for procurement decisions.

At nominal Z6.6, the receptacle axis is Z8.33 mm. Its **2.56 ±0.04 mm mating mouth** nominally spans Z7.05–9.61 mm, within the reserved Z6.7–10.7 aperture. Its nominal body width leaves 0.53 mm each side within the 10 mm width. These are dimensional comparisons, **not exact solid interference results**.

A conservative rectangular bound for the whole 3.31 mm profile spans Z6.6–9.91 mm, crossing the aperture's lower limit by **0.10 mm**. The mouth fits while the shell's exact contour, seating tolerance and case-wall intersection remain unchecked. Do not assume the 0.10 mm is guaranteed solder stand-off or silently raise the PCB. The native opening, board-edge setback, the manufacturer's plug/receptacle mating view, actual cable overmould and cartridge insertion must be checked together in Fusion before committing J1. No external dimensions or cutouts were changed for this proposal.

The v4 native audit places the PCB lower edge at **Y177.5 mm**, the nominal battery end at **Y170.0 mm**, and battery-retention bounds at **Y171.2 mm**. If the connector's marked PCB-edge/mating face is aligned at Y177.5, its 7.35 mm body extends to **Y170.15**: only **0.15 mm nominal Y gap** to the battery, and **1.05 mm overlap of conservative retention bounds**. The retention may leave the centre open; this is not a confirmed solid collision. It is a required exact-fit check. The existing generic 6 mm body reservation does not cover the real 7.35 mm length. A face at Y177.5 also lies 2.5 mm inside exterior Y180, so actual plug seating/access cannot be assumed from mouth dimensions alone.

GCT's linked 3D preview identifies the `USB4105-XX-A-060` variant. Its TraceParts endpoint returned HTTP403; a publicly downloadable manufacturer-exact STEP for the unsuffixed part was not established. The installed KiCad generic model is not being relabelled a verified manufacturer-specific model. No guessed STEP-to-assembly transform was supplied.

## Current native CAD checkpoint

The existing saved **pop!calc v9** moves the CAD connector reservation to **X74.5 mm**, outside the battery band, and adds a rear-shell plug opening. `Phase27Prototype/reports/usb-integration-applied.json` records the body reservation X70.03–78.97/Y170.15–177.5/Z6.6–9.91 mm and a provisional plug reservation. The earlier X47.5 mm fit problem above remains historical evidence explaining that change. The native source still has195 parameters; USB work adds nine history entries for1,526 total.

These are bounding envelopes and a nominal CAD opening, not a manufacturer-exact unsuffixed STEP, a universal overmould envelope or physical connector mating proof. The imported PCB's actual mounting datum, four shell stakes, locating holes, solder/assembly tolerances, actual cable nose/overmould, strain relief and service access still require verification. No PCB component was moved and J1 remains unassigned in the production schematic. A native feature containing the word "approved" does not replace the owner's electrical/placement approval.

## Quantity-one sourcing snapshot

Fresh supplier pages retrieved 24 October 2026; stock/prices may change, delivery extra. Nothing ordered.

| Supplier | Exact code | Quantity1 displayed | Displayed stock |
|---|---|---:|---:|
| [DigiKey UK](https://www.digikey.co.uk/en/products/detail/gct/USB4105-GF-A/11198441) | 2073-USB4105-GF-ACT-ND, cut tape | **£0.60 ex VAT / £0.72 inc VAT** | 90,922 |
| [Mouser UK](https://www.mouser.co.uk/en/ProductDetail/GCT/USB4105-GF-A?qs=KUoIvG%2F9IlY%2FMLlBMpStpA%3D%3D) | 640-USB4105-GF-A, cut tape | **£0.601**; confirm tax/delivery at checkout | 400,459 |

Earlier cached search snippets showed different quantities and £0.59; the refreshed pages above supersede those figures. This is not a complete prototype-cost estimate.

## Review files and actual checks

[Isolated native schematic](../hardware/rev1/proposals/phase27-usb/usb-connector-review.kicad_sch), [five-part comparison BOM](../hardware/rev1/proposals/phase27-usb/bom-review.csv), [17-terminal current/proposed net comparison](../hardware/rev1/proposals/phase27-usb/pin-net-review.csv), and [machine evidence](../hardware/rev1/proposals/phase27-usb/evidence/audit.json). The nonphysical X701 boundary is not another selected connector. Existing passive MPNs are explicitly unselected.

Reproduce from the repository root:

```powershell
python hardware/tools/phase27_usb_review.py --current
```

KiCad10.0.5 exported/reloaded the native netlist, rendered the schematic and ran **isolated-review ERC:0 errors/0 warnings**. All17 J1 terminal/net comparisons and native pad checks passed. This is not a new production ERC result or a physical fit test. All23 protected production files retained their hashes; PCB SHA256 before/after:

`e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`

**Approval needed:** the exact unsuffixed GCT part and its reviewed footprint, subject to the final Fusion shell/plug/retention check and whole-port electrical policies above. After approval, J1 value/MPN/datasheet/footprint can be updated in the production schematic; PCB synchronization, placement and routing remain manual. Until then this remains an isolated proposal and Rev1 remains DESIGN IN PROGRESS.
