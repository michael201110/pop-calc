# JPEG decoder provenance and notices

The three TJpgDec sources in this directory come from Espressif's official
`esp_jpeg` component in `idf-extra-components`, pinned to commit
`e853ea7317f92b33435efd6b13ab92677895c1ec`:

https://github.com/espressif/idf-extra-components/tree/e853ea7317f92b33435efd6b13ab92677895c1ec/esp_jpeg

TJpgDec R0.03 is copyright (C) 2021 ChaN. Its source notice permits use,
modification and redistribution for personal, nonprofit and commercial products
under the user's responsibility, without warranty, requiring retention of the
copyright notice. The complete original notice remains at the start of
`tjpgd.c`. Espressif distributes the component under its accompanying Apache 2.0
license, preserved in `LICENSE-ESPRESSIF.txt`. Preserve both when redistributing.

No Espressif FreeRTOS wrapper, ROM implementation, image assets, or other
third-party decoder is included. The source files, upstream URLs and original
SHA-256 checksums are recorded in `provenance.json`.

pop!calc modifications, 24 October 2026:

- Fixed-width integer definitions use `stdint.h` on Windows and embedded builds.
- Explicit allocation casts allow the C core to be included once by the portable
  C++17 wrapper. Compile `jpeg_preview.cpp`, not `tjpgd.c` separately.
- A fixed 8 KiB pool, 1 KiB input buffer, RGB565 output, software scaling and
  arithmetic clipping are selected. No target ROM alias or implicit Huffman
  tables are enabled. Public decoder symbols are prefixed to avoid collisions.
- Dequantization products and IDCT intermediate arithmetic are widened to 64
  bits. DC accumulator and transformed output narrowing are checked and invalid
  ranges rejected, rather than allowing hostile entropy to overflow or wrap.
- The application wrapper validates a deliberately limited baseline JPEG subset
  before allocation, enforces source/output/work bounds, and supports cooperative
  cancellation, deadlines and scheduler yields. This is software hardening, not
  a claim of a security audit or formal decoder verification.

Original test JPEGs are generated for pop!calc tests. Pixel reference samples use
Pillow's independent libjpeg decoder. They are not photographs from the camera.
