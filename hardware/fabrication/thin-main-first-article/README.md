# Archived thin main board

This archive records the PCB used for the 14.52 mm slim enclosure. Use the Rev1 fabrication release for current orders. [Current Rev1 release](../rev1-20261129-single-sided/RELEASE.md)

The PCB integrates the 1.8 V display supply and reset conditioner. Its camera tail is hand-terminated at the J60 land row.

[Complete thin board package](../popcalc-thin-main-first-article.zip) · [Archived thin Gerbers](popcalc-thin-gerbers.zip) · [Restore the thin KiCad project](../../../docs/kicad-history.md#thin-main-board) · [Slim display flex RFQ](../../display-flex-thin/README.md)

- Quote four-layer FR-4 on the original controlled-impedance stack at nominal 1.00 mm, ENIG, matching the controlled copper geometry and return planes. Use the same stack targets as the [audited Rev1 release](../rev1-20261125-pcb-audit/RELEASE.md).
- Supply the [assembly BOM](assembly/popcalc-thin-bom-jlcpcb.csv), [machine placements](assembly/popcalc-thin-cpl-jlcpcb.csv) and [quote or consignment list](assembly/popcalc-thin-consignment.csv). Of 236 placements, 179 have catalogue codes and 57 fall on six quote or consignment lines. All 236 placements and the paste stencil are on the front. J60 is a bare hand-termination land. Check the regulator and reset-buffer orientation in the assembly preview.
- C58, C100 and C101 use Murata GRM188Z71A475KE15D. C100 and C101 are the 4.7 µF input and output capacitors for the 1.8 V display regulator. The latest artwork also strengthens the J1 D+ junction and U8 pin 5 feed. [PCB reliability evidence](../../validation/pcb-hardening-20261129/README.md) · [C913474 catalogue entry](https://jlcpcb.com/partdetail/983793-GRM188Z71A475KE15D/C913474)
- The latest main board has parallel 3.3 V feeds, the C14–C17 capacitor bank beside the regulator, and updated display trace widths and ground-return vias. Use the matching Gerbers, drills and CPL together. [Current electrical and fabrication checks](../../validation/pcb-power-display-20261129/README.md)
- The JST ADH battery header J2 sits at KiCad X 61.880 mm, Y 86.100 mm. Pin 1 points toward the screen and the leads exit toward the left edge. The 0.60 mm fuse feed and 0.41 mm nominal clearance for the harness are recorded in the [single-sided conversion report](../../validation/single-sided-20261129/README.md).
- The green Kingbright APT1608SGC at D50 sits under the top-bar exam lens at KiCad X 96.600 mm, Y 26.500 mm, rotated 90° on the front. Its cathode is toward the keys at Y 27.325 mm. Verify the polarity in the assembler preview against the [exam LED map](../../docs/exam-mode-hardware.md). Have the manufacturer perform bare-board electrical test using [IPC-D-356](check/popcalc.ipc356).
- Inspect and bring up one first article before committing a larger batch. Keep the camera and battery disconnected and JP1 open until the matching flex, connections, and power gates pass. [Home bring-up guide](../../../docs/home-build.md)

Gerbers, drill, IPC-D-356 and BOM/placement were regenerated from the source hash in the check folder. KiCad passed schematic ERC, DRC, connectivity and schematic parity. Supplier stackup, assembly availability and physical system qualification are still open. [Verification](check/release-counts.json)

## Parts to arrange with the assembler

Confirm packaging, feeder format and overage with the assembler before purchasing any consigned parts. The catalogues identify exact parts. Actual availability follows the quote.

| Reference | Exact part and source |
|---|---|
| SW1–SW52 | Panasonic EVP-0AFB65, 0.65 mm and 1.6 N. [Cut tape or reel](https://www.digikey.com/en/products/detail/panasonic-industry/EVP-0AFB65/7561424) |
| D50 | Kingbright APT1608SGC. [Cut tape or reel](https://www.digikey.co.uk/en/products/detail/kingbright/APT1608SGC/1747519) |
| U1 | Waveshare ESP32-P4-Module V1.1, SKU 28101. Confirm the exact module and single-reflow handling. [Waveshare's module documentation](https://docs.waveshare.net/ESP32-P4-Module/) |
| J2 | JST BM03B-ADHSS-GAN-ETB(HF). Obtain the white, full three-contact header through the assembler or JST. [JST drawing](https://www.jst-mfg.com/product/pdf/eng/eADH.pdf) |
| SW53 | C&K JS102011SABN with gold contacts. [Exact ordering code](https://www.digikey.com/en/products/detail/c-k/JS102011SABN/21397186) |
| U401 | Winbond W25Q512JVEIM. The exact M part is listed in tray format, which needs feeder approval. [Exact tray part](https://www.digikey.com/en/products/detail/winbond-electronics/W25Q512JVEIM/10244709) |
