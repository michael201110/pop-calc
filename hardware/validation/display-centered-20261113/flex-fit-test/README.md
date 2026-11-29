# Newhaven display flex test board

Use this passive 54 × 76 mm, two-layer board to check connector seating, latch operation and pin order on the actual Newhaven panel. The Gerber ZIP is for bare-board fabrication. The board has no holes, vias or powered components. Install the sockets to test by hand. Each socket contact connects to its own exposed probe pad.

| Ref | Part | Flex and entry |
|---|---|---|
| J1 | Omron XF2M-4015-1A | 40-pin TFT, copper faces up for the keyward return. With the flex in that pose, probe 40 corresponds to TFT pin 1. |
| J2 | Molex 52271-0679 | 6-pin touch, copper faces the PCB. Newhaven recommends this socket. Use it to establish how the sample seats and latches. |
| J3 | Kyocera AVX 086224006001800+ | 6-pin touch, copper faces up for the keyward return. Probe 1 is on the left in the top view with the socket opening toward you. |

Use a bare or unwired panel. Verify continuity from each probe pad to its corresponding accessible flex contact or known panel-side test point. Inspect full insertion and latch travel, and check adjacent probe pads for shorts before inserting the panel. If the flex traces are inaccessible, use a marked reference flex of the same dimensions for the pin-order check and use the panel itself to verify seating. With the panel seated, its electronics may connect some pins internally. Do not apply power to this board.

The three sockets are spaced for probe access. Use the main board and panel together to check the final bend, strain relief, latch access and the first row of keys.

KiCad 10.0.5 reported zero DRC violations and zero open connections. The view shows the bare copper and the available J1 model. The manufacturer drawings control J2 and J3 orientation and dimensions.

- [Newhaven panel drawing, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)
- [Omron XF2M drawing](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf2m.pdf)
- [Molex 52271 drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/522/52271/522710779_sd.pdf)
- [Kyocera 6224 drawing BJS6224045](https://ele.kyocera.com/assets/products/connector/drawing/BJS6224045.pdf)
