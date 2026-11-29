# Focus display host cable for the bench

Use this 50.00 × 20.50 mm straight flex with the [audited Rev1 main board and rigid Focus adapter](../focus-display-adapter/README.md). The two sets of 40 fingers face the same side, at a 0.50 mm pitch. Pin n connects to pin n across the cable. The connector uses dual-sided contacts, so arrange the boards to preserve pin 1 on both ends. Verify it by unpowered continuity before enabling the display.

[KiCad project](popcalc-focus-bench-cable.kicad_pro) · [Fabricator RFQ artwork](popcalc-focus-bench-cable-quote.zip) · [DRC](check-drc.json) · [Routing comparison](routing.json)

## Request these samples

- Two-layer polyimide circuit, 0.12 mm nominal free body. Ask for the finished construction and bend requirements. Keep the board and adapter unstacked and the cable in a broad curve during the bench test.
- Gold contacts per connector drawing, with 19.50 ±0.05 mm first-to-last contact span and 20.50 ±0.05 mm finished tongue width. Each footprint uses 0.35 mm wide fingers and 3.56 mm contact lengths, set back 0.24 mm. Orient pin 1 consistently. Both tongues need a finished **0.30 ±0.05 mm** thickness. Consult the connector drawing for the end profiles and reinforcement. [Aratas XF2M contact and reinforcement drawing](https://www.aratas.com/system/files/datasheet_pdf/G146-E1.pdf)
- Use PI reinforcement on the back face at both ends. Keep the first 6 mm flat, including the ground vias. Ask the flex shop to review a gang coverlay opening at the gold fingers, keep adhesive away from the socket contacts, and confirm the exposed contact length.
- Target **100 Ω differential** on pins 21/22 (clock), 24/25 (data 1) and 27/28 (data 0). The layout uses 0.12 mm traces and a 0.18 mm internal pair edge gap. The pairs stay on the front and have equal geometric lengths within each pair. Have the chosen shop solve its real stackup and verify impedance. Review any resulting width or spacing change before accepting samples. The back reference plane is stitched to the connector ground pins at both ends. [Flex impedance design guide](https://jlcpcb.com/help/article/fpc-impedance-trace-width-spacing)
- Request continuity and short testing with the provided IPC-D-356. The reference plane is tied to the fourteen ground contacts on the audited main board. Check the actual main and adapter netlists as part of sample inspection.

KiCad checks geometry and connectivity. The finished tongues, impedance, folded orientation and signal performance require a sample. The [slim case uses a different flex](../display-flex-thin/README.md).
