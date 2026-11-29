# Thin main board first article

This fabrication package matches the KiCad board used for the 14.52 mm slim enclosure. The PCB integrates the 1.8 V display supply and reset conditioner. Its camera tail is hand-terminated at the J60 land row.

[Main Gerber upload ZIP](popcalc-thin-gerbers.zip) · [KiCad project](../../validation/thin-redesign/pcb/popcalc.kicad_pro) · [Slim display flex RFQ](../../display-flex-thin/README.md)

- Quote four-layer FR-4 on the original controlled-impedance stack at nominal 1.00 mm, ENIG, matching the controlled copper geometry and return planes. Use the same stack targets as the [audited Rev1 release](../../fabrication/rev1-20261125-pcb-audit/RELEASE.md).
- Supply the [assembly BOM](assembly/popcalc-thin-bom-jlcpcb.csv), [machine placements](assembly/popcalc-thin-cpl-jlcpcb.csv) and [quote or consignment list](assembly/popcalc-thin-consignment.csv). Of 236 placements, 179 have catalogue codes and 57 fall on six quote or consignment lines. There are 229 top-side and seven bottom-side placements. J60 is a bare hand-termination land. Check the orientation of the bottom-side regulator and reset buffer in the assembly preview.
- C100 and C101 use Murata GRM188R71A225KE15D, and C102 uses the board's existing Yageo 100 nF X7R type. The corrected sourcing fields preserve the same footprint, tracks, drill data and placement. [C100 and C101 catalogue entry](https://jlcpcb.com/partdetail/MurataElectronics-GRM188R71A225KE15D/C86018) · [C102 catalogue entry](https://jlcpcb.com/partdetail/C14663)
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
| J2 | JST BM03B-ADHSS-GAN-ETB(HF). Obtain the white, full three-contact header through the assembler or JST. [JST drawing](https://www.jst.fr/core/file.get?path=doc%2Fjst%2Ffamily%2Fpdf%2Feadh0125.pdf) |
| SW53 | C&K JS102011SABN with gold contacts. [Exact ordering code](https://www.digikey.com/en/products/detail/c-k/JS102011SABN/21397186) |
| U401 | Winbond W25Q512JVEIM. The exact M part is listed in tray format, which needs feeder approval. [Exact tray part](https://www.digikey.com/en/products/detail/winbond-electronics/W25Q512JVEIM/10244709) |
