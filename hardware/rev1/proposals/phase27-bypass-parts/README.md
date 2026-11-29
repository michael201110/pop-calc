# Existing bypass capacitors — exact part review

Candidate for C2,C7,C401: **YageoCC0603KRX7R7BB104**,100nF16V±10%X7R0603. Review only, not a production assignment or purchasing release. `part-candidates.csv` is source-derived, not a replacement BOM.

Run `python hardware/tools/phase27_bypass_review.py`. It verifies23 protected source hashes, actual symbol fields and native-netlist connectivity, parses the exact manufacturer sheet and measures the existing KiCad land. Evidence: `D:/popcalc-offload/phase27-bypass-parts/`. Schematics,BOMs,PCB andFusion unchanged.

Sources downloaded25October2026 and visually inspected throughPDFskill:

- [Exact manufacturer sheet](https://www.yageogroup.com/download/specsheet/CC0603KRX7R7BB104), generated10/25/2026. SHA256`4cad246b651e498e15acf745e113b4814f99782c019c73ba7836e369df064651`.
- [General-purposeX7R family](https://www.yageogroup.com/content/datasheet/asset/file/UPY-GPHC_X7R_6_3V-TO-250V),V27,6March2026. SHA256`3aa10c5d01fbea28f638f1e4bca56a14b9b3342f593d68641830b1cbdb3720e6`.

Maximum body1.7×0.9×0.9mm; termination length0.2..0.6mm. StockIPC nominal land: two0.9×0.95mm pads atX±0.775mm,0.65mm inner gap,2.45mm outer span. Native measurements do not prove an exact manufacturer-approved mounting pattern. Current family sheet has no recommended-footprint table; do not substitute automotive-series guidance. Mounting/assembler review remains before assignment.

C2/C401 are3.3V-to-GND bypasses;C7 isUSB_VBUS-to-GND.16V satisfies existing nameplate requirements without value/net/footprint changes, but does not qualify transients, biased capacitance, rail behaviour or placement inductance. Existing10V labels remain unchanged.

**C6 excluded:** BAT_SENSE filter throughR4/R5 and dischargeR45 requires separateADC settling/impedance/leakage/effectiveC review. Bulk regulator caps/C402 are outside scope. Simulations are not specifications; no DC-bias minimum credited. Manufacturer lifecycle/lot/current sourcing not established; no prices/stock promised or orders placed.

Next: applicable general-purpose mounting guidance or assembler-approved comparison, then a bounded routine-passive metadata update and freshERC/BOM/source checks. No new architecture/major component approval implied.
