> Phase19 current decision: HOTHMI non-touch LCD concept, minimum3.5-inch landscape. Exact model/documentation verification remains pending; previous named panels are leads, not newly finalised selections. See [current tracker](component-selection.md).

> Phase5 qualification supersedes missing-data summaries below: manufacturer reference HPW10/HBP48/HFP48,VPW10/VBP20/VFP20,PCLK30MHz,two lanes is now visually verified. No-touch shop option is$18/listed in stock,without an exact SKU/revision guarantee. See display qualification (archive reference `display-qualification.md`). Electrical release remains provisional.

# Display selection — Phase 4 requirements reset

> **Historical record, superseded for Rev1.** The owner selected Newhaven **NHD-3.5-640480EF-MSXP-CTP** on 27 October 2026. Its current status is tracked in [component selection](component-selection.md) and [the Phase 27 sourceability review](../../docs/phase27-sourceable-parts-review.md). The selected FL7703NI display controller documents two-lane operation for the ESP32-P4; panel power, backlight, touch wiring, connector fit and physical bring-up remain incomplete.

Status: engineering recommendation, **no production panel selected**. Checked 19 October 2026. This supersedes Phase 3 and the archived early Phase 4 compact-panel studies. Minimum diagonal is **3.5 inches**; landscape, IPS, preferably 1280×720 or higher. Touch is optional. Width/height may increase;13–14 mm depth requires physical verification.

## Recommendation

Use **HOTHMI TFT-H035B22WVIST8N20 V3-0**, without touch, as the best documented compact development fallback. Its landscape resolution is **800×480: an acceptable compromise, not HD**. It has a dimensioned drawing, explicit two-lane DSI pinout and vendor initialization. Allow **95 W ×180 H ×14 D mm** for the next mock-up. Exact sample price, stock, supplied revision and approved scan timings still need confirmation. This is a development recommendation, not a production selection or a reason to close the HD search.

An immediately orderable alternative is **Focus E35RD-MW420-C**: explicit two-lane DSI, full specifications/code, **US$85.69, eight listed in stock**. Its bonded touch assembly is much larger:96.30×60.16×4.46 mm in landscape. Study 101×188×14 mm;100 mm is marginal under the allocated rails/tolerances. Keeping bonded glass does not require touch firmware. Do not remove a bonded layer to claim bare-LCD dimensions.

Best HD lead: **APTUS DBT035GEC20M043A**, native 720×1280, rotated 1280×720. Its published assembly is attractive but lane count, connector definition and complete drawing are missing. It is **unverified**, not an electrical substitute. There are not five fully verified available candidates; see finalists (archive reference `display-finalists.md`).

## Exact electrical evidence

HOTHMI [product](https://www.hotlcd.com/productdetail/1973), [family specification](https://www.hothmi.com/wp-content/uploads/2026/06/hothmi-3.5-inch-sunlight-readable-tft-mipi-st7701s.pdf), Rev 0-1, 11 June 2026; local `hardware/datasheets/hothmi-st7701s.pdf`. Page 5 identifies **8N20 V3-0**, not a guessed 7N20. Pages 6–7 describe different touch assemblies. Website marketing erroneously says four lanes; drawing/page 8–9 pin table expose D0/D1 only. Confirm that discrepancy with supplier before adapter procurement.

HOTHMI20-pin 0.5 mm FPC:1–5 family touch INT/SDA/SCL/reset/supply (confirm non-touch disposition; leave unconnected until specified);6VCI;7IOVCC;8GND;9D1+;10D1−;11GND;12CLK+;13CLK−;14GND;15D0+;16D0−;17GND;18RESX;19LEDK;20LEDA. VCI3.0–3.3 V, IOVCC1.65–3.3 V per drawing. Backlight **12 V×80 mA=0.96 W** at 800 nit before driver loss and panel logic. Do not apply the touch variant's 55 mA/500 nit point as guaranteed bare-panel behavior. Characterise lower brightness on the sample. The specification includes initialization and PHY AC limits; approved pixel clock, porches, sync widths, video mode, lane rate and RGB565/888 configuration must be obtained for the exact supplied panel.

Focus [product/stock/code](https://focuslcds.com/product/e35rd-mw420-c/) and [specification](https://focuslcds.com/wp-content/uploads/2025/08/E35RD-MW420-C_Spec.pdf): physical page 3 drawing, page 5 pinout, pages 9–10 electrical/backlight.20-pin 0.5 mm pinout is **different**:1NC, 2LEDK, 3NC, 4LEDA, 5NC, 6VCI, 7IOVCC, 8NC, 9RESET, 10GND, 11D1+, 12D1−, 13GND, 14CLK+, 15CLK−, 16GND, 17D0+, 18D0−, 19/20GND. Separate 8-pin touch tail. VCI3.3 V typical; IOVCC1.8 V typical, 1.65–3.6 V range;38 mA panel current is typical, not worst-case. LED21 V×20 mA=**0.42 W** at 420 nit. ST7701S/FT5436. Web recommends FH12 while PDF specifies FH19C-20S-0.5SH(10): resolve connector/contact-side discrepancy. Review vendor code for exact timings; no measured P4 configuration is claimed.

## P4 and actual module compatibility

Waveshare module pads 34/35=D1+/−, 36/37=CLK−/+, 38/39=D0+/−;33/40GND. These are module pads, not bare-chip GPIO numbers. There are **two lanes**, not four. Map by signal/polarity; matching contact counts do not imply matching pinouts. DSI PHY2.5 V, panel logic supply and boosted LED supply are separate requirements.

[ESP-IDF DSI API](https://docs.espressif.com/projects/esp-idf/en/latest/esp32p4/api-reference/peripherals/lcd/dsi_lcd.html) provides DBI command transport/DPI video. [Official ST7701 driver](https://components.espressif.com/components/espressif/esp_lcd_st7701/versions/2.0.3/readme) supports DSI; that does not prove either exact panel. Import panel-specific commands, verify rail/reset sequence, color packing and approved timing on hardware. Rotate portrait panels 90° physically; retain native scan raster where required and rotate rendering into it. Do not assume efficient hardware axis swap.

P4 RGB support does not solve the present GPIO allocation:18/24data bits plus clocks would displace keys, SD or radio reservations. SPI also needs a new allocation review. LVDS/HDMI need an active bridge and separately verified power/timings/space. Four-lane-only DSI cannot be passively adapted to two lanes.

The HOTHMI drawing also cautions against long static patterns/image retention; obtain a suitable static-content duty specification and validate calculator idle behavior on the sample.

No final FPC, LED driver, panel rails or footprint was added to KiCad. Existing precursor switch supplies neither 12 V nor 21 V backlights. Native files remain unchanged; their old compact-display annotations are superseded by these documents. See performance (archive reference `display-optimisation.md`), [mechanics](mechanical-constraints.md), [decision gates](design-decisions.md).
