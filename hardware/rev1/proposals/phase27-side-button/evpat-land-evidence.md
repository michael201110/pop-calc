# EVPAT2L1B000 land-pattern evidence

## Finding

Panasonic's official exact-part CAD download query currently reports no matching files. I found no downloadable Panasonic DXF, ECAD footprint, or other machine-readable land data for `EVPAT2L1B000` in this focused search.

The archived Panasonic 2025 catalog (`ANCTB25E`, 202507), printed page3 (fourth PDF page), contains **“PWB land pattern for reference.”** It shows recommended solder areas and no-solder areas, board edge and push-plate orientation, and dimensional chains. Examples include3.4±0.05,2.2±0.05,1±0.05 and2.7±0.05mm, two Ø0.55 features and two R0.375 features. The1.05mm dimension is +0.1/0, not +0.1/−0.05. General dimension tolerance is±0.1mm unless otherwise specified. The drawing specifies soldering thickness `t = 0.12±0.02 mm` and warns that added lands or vias can affect switch tilt and solderability.

The same page gives a circuit diagram and a separate back view with terminal numbers 1 and 2. This establishes the two SPST contact terminals; it does not assign a net to each physical recommended land region or enumerate the ground-terminal lands.

## Footprint consequence

Nominal geometry appears derivable from these dimensional chains; an explicit coordinate/vertex table or downloadable CAD is not intrinsically necessary to construct a footprint. A second primary source, the exact-part **reference specification Issue20170199, sheet2/8**, was downloaded and inspected separately. It repeats the dimensioned pattern and general tolerance rather than adding a terminal-to-land contract.

The remaining release blocker is the electrical assignment of the land groups: contacts1/2 are shown separately, the product specifies a ground terminal, but neither inspected land plan explicitly maps each recommended land region to contact1,contact2 or ground. Swapping the two nonpolar SPST-NO contacts is harmless here; confusing a contact land with a case/ground land is not. Obtain manufacturer confirmation of that mapping before assigning a complete production footprint. No footprint was created in this bounded investigation.

The exact-part formal PDF is retained on the offload drive at `D:/popcalc-offload/EVPAT2L1B000-formal-reference-specification-20170199.pdf`. The existing PCB/body overlap and required edge/notch reconciliation remain separate physical-layout blockers; this evidence does not authorise changing the board outline.

## Manufacturer sources

- [Panasonic exact-part product page](https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evpat2l1b000)
- [Panasonic official CAD query for EVPAT2L1B000](https://industry.panasonic.com/jp/ja/downloads?part_no=EVPAT2L1B000&small_g_cd=203&tab=cad) — currently reports no matching data.
- [Panasonic reference specification PDF](https://industrial.panasonic.com/cdbs/www-data/pdf/ATK0000/ATK0000COS4620.pdf) — confirms the exact part and points to its recommended land pattern on page 2; it is an older reference specification.
- Panasonic 2025 catalog `ANCTB25E` (202507), page 3, local source: `hardware/mechanical/fusion360/Phase26CSidePower/manufacturer/evpat.pdf` and its rendered page `evpat-page-3.png`.
