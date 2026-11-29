# Luna Medium display connector and envelope check

**Read-only evidence note — 26 October 2026.** No production schematic, BOM, PCB, Fusion document, or source display package was edited. This closes only the connector-thickness investigation and records an alternate module envelope screen; it does not approve either display for release.

## Panel tail versus 20-way 0.5 mm mates

The existing selected panel lead remains HOTHMI TFT-H035B22WVIST8N20 V3-0. Its drawing gives the FPC tail thickness as **0.30 ± 0.10 mm**, or 0.20–0.40 mm across its stated tolerance ([HOTHMI family drawing](https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf), physical p. 5; archived copy `hardware/datasheets/hothmi-st7701s.pdf`).

The exact existing mate candidate, **Hirose FH12-20S-0.5SH(55)**, has the manufacturer acceptance range **0.30 ± 0.05 mm** (0.25–0.35 mm), per Hirose drawing EDC3-150229-11 p. 5 (official [product page and source documents](https://www.hirose.com/en/product/p/CL0586-0524-9-55); local archived drawing `hardware/datasheets/phase27-research/display/hirose-fh1220s05sh55-drawing-2d.pdf`). Therefore the overlap is only **0.25–0.35 mm**, a 0.10 mm slice of the panel's 0.20 mm tolerance span. Panel tails at 0.20–<0.25 or >0.35–0.40 mm fall outside the connector's stated range. Nominal 0.30 mm agreement is not tolerance compatibility; do not treat this mate as closed without written supplier acceptance of this exact pair or a panel tail specification that narrows the delivered range.

A documented 20-way alternative checked was JST **20FLZX-RSM1-A-TB**. JST identifies FLZX as 0.5 mm pitch, 20 circuits, bottom contact, and **0.3 mm FFC/FPC thickness** ([JST FLZX manufacturer page](https://www.jst-mfg.com/product/index.php?lang=2&series=81)). That published nominal does not establish accommodation of 0.20–0.40 mm, so it does not resolve the same tolerance gap. No manufacturer source found in this bounded check establishes a suitable exact 20-way 0.5 mm SMT mate covering the full HOTHMI range or a permitted tolerance accommodation.

## Waveshare 3.5-inch DSI LCD (H) complete-module envelope

The official Waveshare wiki lists a 3D STP resource and a 2D mechanical drawing for this module ([manufacturer wiki](https://www.waveshare.com/wiki/3.5inch_DSI_LCD_%28H%29)). I read the linked full assembly model, `3.5 inch DSI LCD (H)_3d-20251129.stp`, without importing it into or modifying Fusion. Its STEP length unit is millimetres. The bounding box of all `VERTEX_POINT` coordinates in the BREP is **89.140 × 56.000 × 10.545 mm** (SHA-256 `759baac880a6dd63eb9252922661ab9ae1e53797b233e882a58c938610a95629`). The first two axes agree with the dimensions in Waveshare's [2D manufacturer drawing](https://files.waveshare.com/wiki/3.5inch_DSI_LCD_H/3.5_inch_DSI_LCD_H-2D-PDF.pdf): 88.87 mm lens OD and 56 mm board width. The third BREP axis is the full model's Z envelope, including assembled module features; it is a screening dimension, not a confirmed datum-to-datum installation depth.

Against the existing HOTHMI rigid allocation of **86.81 × 51.52 × 3.8 mm** in the Phase 27 review audit, this alternative is about **2.33 mm longer**, **4.48 mm wider**, and **6.745 mm thicker** at model-envelope level. The Waveshare unit therefore is not a drop-in substitute within the current display reservation; adopting it would require a new enclosure/interface fit review. This is only a bounding-box exclusion screen: no new CAD interference study or model change was performed. Waveshare documents a different 15-pin, 1.0 mm interface and its own display module, so this unit also is not a connector-only replacement for the HOTHMI bare panel.

## Reproduction notes

The STEP archive was retrieved from the manufacturer-linked `3.5_inch_DSI_LCD_H_3D-STP.zip` resource and extracted outside the repository at `D:\popcalc-offload\display-fit-20261026\`. BREP bounds above were computed from coordinates referenced by STEP `VERTEX_POINT` entities; millimetre units are declared in the STEP file. This avoids the unrelated drawing dimensions also present in the file's annotation geometry. The HOTHMI reservation dimensions are copied from the existing Phase 27 native audit; no live Fusion document was queried or altered.

**Disposition:** keep the HOTHMI connector fit open. The existing exact mate is nominally correct but not tolerant across the documented panel range; the checked alternative module is too large for the current display allocation and is electrically/mechanically a different assembly.
