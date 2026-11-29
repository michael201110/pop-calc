# Display logic rail: isolated candidate review

**UNAPPROVED. Not production or electrical qualification.** Open `display-logic-review.kicad_sch` with its local symbol library/table. This is a logic-load-only MIC5504-3.1YMT study; it does not replace the existing display/backlight review or approve a regulator.

- UDFN pin map:1 VOUT,2 GND,3 EN,4 VIN; exposed land5 GND. Native copper bounds match the rotated manufacturer land drawing. No PCB was created or changed.
- EN follows the proposed switched input; no independently powered GPIO drives it. Required local input/output capacitors are explicit, with exact MPNs, effective capacitance and lands still unresolved.
- The backlight **must not** load this300 mA rail. At the existing study point, LED+sense power requires301.57 mA even with ideal3.1 V conversion. This is a calculation, not measured efficiency or LED-current approval.
- Panel maximum logic current, headroom/temperature/line/load budget, reset isolation and power sequence remain blocked. A3.3 V regulator is not automatically compatible with the panel's ceiling.

Reproduce: `python hardware/tools/phase27_display_logic_review.py`.

`evidence/audit.json`, `native-land.json`, `erc.json`, `review.net`, the rendered schematic, pin-net CSV and three-part review BOM record the actual checks. Both capacitor footprints deliberately remain unassigned. Failed intermediate ERC/dependency runs are retained separately; they are not passing results. The corrected local library resolved the ERC library-lookup failure; no production/global table or rule was changed.

Sources: [Microchip DS20006006C](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MIC5501-02-03-04-300mA-Single-Output-LDO-in-Small-Packages-DS20006006.pdf) pp3,9,10,17; [TI TPS61165 RevE](https://www.ti.com/lit/ds/symlink/tps61165.pdf) pp3,5; archived HOTHMI `hardware/datasheets/hothmi-st7701s.pdf` physicalp15. Manufacturer PDFs/page images remain cached on D:; no physical test or purchase occurred. Exact document hashes are recorded in the source evidence.
