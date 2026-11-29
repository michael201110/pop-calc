# BSS138BK comparison for the Q2/Q3 power-sense prototype

## Additional lower-gate-charge candidate — 27 October 2026

**onsemi FDN028N20** is another documented SOT-23 G1/S2/D3 candidate for Q2/Q3, not yet adopted. Its 25 °C datasheet gives 45 mΩ maximum at VGS=2.5 V / ID=4.4 A, ±12 V absolute VGS, 600 pF maximum input capacitance and 6 nC maximum gate charge at the stated 4.5 V / 5.2 A / 10 V test conditions. The hot 41 mΩ maximum is specified at VGS=4.5 V, not at the minimum actual drive. These ratings do not guarantee the actual low-current or hot operating point, shutdown sequencing or safety. The 600 pF remains materially above the original 2N7002's 50 pF maximum measured under its own conditions; those different conditions cannot be treated as a guaranteed timing ratio. The 100 kΩ gate pull-up and leakage, injection, rail collapse, tolerances and actual waveforms still need analysis and bench measurement. Current sources: [onsemi datasheet](https://www.onsemi.com/download/data-sheet/pdf/fdn028n20-d.pdf) and [Mouser listing](https://www.mouser.com/en/ProductDetail/onsemi/FDN028N20?qs=jFK2DQXLaBys8j2%2FSCyq1Q%3D%3D). Mouser's listing showed cut-tape availability when checked; stock and UK delivery are not guaranteed. No production schematic or BOM change is implied.

**Review only. No part is selected or adopted.** This addendum compares the exact Nexperia BSS138BK against the PMV16XN electrical candidate already recorded in this review folder. It does not change the production schematic, BOM, PCB, Fusion files, or firmware.

## Exact device and low-drive limits

Nexperia identifies BSS138BK as a SOT23 / TO-236AB N-channel MOSFET with pin 1 gate, pin 2 source, pin 3 drain, matching the reviewed G1/S2/D3 footprint. Its absolute gate-source limit is ±20 V. Datasheet Rev. 1 gives these RDS(on) maxima at Tj=25°C:

| Part | RDS(on) maximum and test point | Relevance to this circuit |
|---|---|---|
| BSS138BK | 6.5 Ω at VGS=2.5 V, ID=10 mA; 2.2 Ω at VGS=4.5 V, ID=200 mA | Neither point guarantees RDS(on) at Q2's 3.3 V or across Q3's 2.85–4.2 V range at the approximately 21 mA initial clamp current. The 2.5 V test current is below 21 mA. |
| PMV16XN | 24 mΩ at VGS=2.5 V, ID=6 A; 33 mΩ at VGS=1.8 V, ID=2.1 A | Its 2.5 V maximum is a much stronger low-drive room-temperature conduction anchor for the 2.85 V minimum Q3 and 3.3 V Q2 conditions. The stated low-drive limits are at 25°C; this is not a hot-resistance guarantee. |

Threshold voltage is not an on-resistance guarantee: BSS138BK's 0.48–1.6 V threshold is specified at only 250 µA, as is PMV16XN's 0.4–0.9 V threshold. BSS138BK's low-voltage RDS row is measured at 10 mA, not the approximately 21 mA clamp condition. Do not extend either number to an unlisted test condition as a guaranteed limit.

Both are rated well above the nominal gate drives in absolute VGS: BSS138BK ±20 V and PMV16XN ±12 V. These ratings do not resolve overshoot during rail sequencing.

## Gate loading and the passive path

BSS138BK has 56 pF maximum Ciss at VDS=10 V, f=1 MHz, VGS=0 V, Tj=25°C; its total gate charge is 0.7 nC maximum at VDS=30 V, ID=300 mA, VGS=4.5 V, Tj=25°C. PMV16XN lists 1240 pF typical Ciss at VDS=10 V, f=1 MHz, VGS=0 V, Tj=25°C and 20.2 nC maximum total gate charge at VDS=10 V, ID=7.3 A, VGS=4.5 V, Tj=25°C. These are materially different test circuits, and PMV Ciss is typical while BSS Ciss is a maximum; use them as gate-loading indicators, not a direct timing ratio.

For a prototype focused on the approximately 21 mA initial Q3 clamp current, **PMV16XN is the better datasheet-backed conduction candidate** because it has a very low guaranteed RDS(on) at a gate voltage below the actual nominal drive and a test current far above 21 mA. **BSS138BK is the lower-gate-loading candidate**, but the datasheet does not guarantee the required on-resistance at 2.85–4.2 V / 21 mA or at Q2's 3.3 V. The 100 kΩ R39 pulls up Q3's gate, so the PMV16XN's larger capacitance/charge could affect Q3 transitions; neither datasheet's switching-time tests bound this circuit's power-off sequence. No turn-off/turn-on timing or hot behavior is claimed here.

R5 remains the passive 10 kΩ path across the nominal 100 nF ADC capacitor. It exists independently of Q3's contribution; this device comparison does not establish safe rail collapse or a discharge-time guarantee.

## Current exact-order-code status

Nexperia's product pages label both BSS138BK and PMV16XN **Production**. Exact order-code/chemical-content tables list BSS138BK,215 (12NC934065729215), BSS138BKVL (934065729235), and PMV16XNR (934068844215) with state **RFS**. This is not evidence of a conflicting lifecycle status: the legacy NXP vocabulary defines RFS as Released For Supply ([primary NXP catalog, section3.1](https://www.nxp.com/wcm_documents/products/related/nxp_rf_manual_18th_edition.pdf)). Do not manufacture a lifecycle blocker from that abbreviation. A current authorized-distributor stock/price quote has not been obtained; that is separate from the manufacturer's Production classification. No alternate BSS138 variant is inferred or proposed.

## Manufacturer sources

- [BSS138BK Rev. 1 datasheet](https://assets.nexperia.com/documents/data-sheet/BSS138BK.pdf)
- [BSS138BK product page](https://www.nexperia.com/product/BSS138BK)
- [BSS138BK order-code / chemical-content table](https://www.nexperia.com/chemical-content/BSS138BK.html)
- [PMV16XN Rev. 1 datasheet](https://assets.nexperia.com/documents/data-sheet/PMV16XN.pdf)
- [PMV16XN product page](https://www.nexperia.com/product/PMV16XN)
- [PMV16XN order-code / chemical-content table](https://www.nexperia.com/chemical-content/PMV16XN.html)
