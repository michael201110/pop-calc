# Sources used for the fx-CG100 research package

The per-image `source_url` (and page/timestamp) in `manifest.json`/`manifest.csv` points back to the
exact page, PDF page or video timestamp. Primary sources:

## Official Casio documents

- **Software User's Guide v2.20 EN** (fx-CG100 / fx-1AU GRAPH, 310 pp., SA2608-C, 8/2026):
  `https://www.casio.com/content/dam/casio/global/support/manuals/calculators/pdf/2022/mutual/f/fx-CG100_1AUGRAPH_Soft_v220_EN.pdf`
  — 553 extracted images, 659 page citations in `features.md`.
- **Hardware User's Guide v2.20 EN** (17 pp., SA2608-B, 8/2026):
  `https://www.casio.com/content/dam/casio/global/support/manuals/calculators/pdf/2022/mutual/f/fx-CG100_1AUGRAPH_Hard_EN.pdf`
  — 15 first-run setup/battery/UI images.
- HTML manual v2.20: `https://support.casio.com/global/en/calc/manual/fx-CG100_1AUGRAPHv220_en/`
- Casio Education US product page: `https://www.casioeducation.com/graphing-calculators/fx-cg100`
- Casio Education international product page: `https://edu.casio.com/intl/calculators/graphing/fx-cg100/`
- Casio Education UK ClassWiz Graphic page and OS updates:
  `https://education.casio.co.uk/classwiz-graphic/`,
  `https://education.casio.co.uk/support/os-files/os-files-os-files-cg100-os/`,
  `https://education.casio.co.uk/blog/your-guide-to-getting-started-with-the-fx-cg100/`
- Casio OS/add-in downloads: `https://edu.casio.com/intl/support/downloads/`
- Casio Japan developer interview (keyboard/labels/font/tabs/popups): `https://www.casio.co.jp/topics/article/2025/K-143`

## TI-Planet articles and galleries (240 images)

- OS 2.10 update test/real Screen Receiver captures: `https://tiplanet.org/forum/viewtopic.php?f=51&t=27228`
- OS 2.20 update (Finance redesign, Dutch language): `https://tiplanet.org/forum/viewtopic.php?f=51&t=27477`
- Comparative test fx-CG100 vs Graph Math+: `https://tiplanet.org/forum/viewtopic.php?f=51&t=26914`
- Additional threads/pages referenced in `manifest.csv` include
  `t=26913`, `t=27215`, `t=26837`, `t=27168`, `t=26966`, `t=26983`, `t=26998`, `t=26634`,
  `t=26836`, `t=27015`, `t=27235`, `t=26776`, `t=26835`, `t=27070`, `t=27357`;
  galleries `album_id=885`, `album_id=125`.

## YouTube videos (128 selected frames)

- Calculator Culture — *Casio fx-CG100 ClassWiz Calculator Review* (`uhIl-BgD1_s`, 48 frames)
- Casio Education UK tutorials: Navigation (`kU8p4QkUl6k`), Exam Mode (`0rGWE8Ql__Y`),
  Country Mode (`dNoxhu8E51w`), Sequences (`2z_v0O6vAPs`), Statistical Analysis (`tGwqfaEv6yU`),
  3D Graphs (`Zey3Q1c2QvA`), launch promo (`eIFfV_a2xH4`)
- The Calculator Guide — unboxing (`HOXyg1YUn9o`)
- CASIO Calculator Education — Main Keys (`aeu1KIhIE9U`)
- Casio Education America — ClassPad.net emulators (`_RguFQZHsO0`)

## Other secondary reading (used in `features.md` / `ux_patterns.md`; not all downloaded as images)

- Eddie's Math and Calculator Blog: `http://edspi31415.blogspot.com/2025/04/casio-fx-cg-100-in-pictures-and-first.html`
- e-Gadget calculator blog: `https://egadget.blog.fc2.com/blog-entry-2507.html`, `-2506.html`, `-2497.html`,
  `-2510.html`, `-2511.html`; category `https://egadget.blog.fc2.com/blog-category-57.html`
- HPMuseum threads: `https://www.hpmuseum.org/forum/thread-23465.html`, `thread-23716.html`, `thread-23800.html`
- Reddit / kbin discussion snippets: `https://kbin.earth/index.php/m/calculators@midwest.social/t/2124470/...`
- GitHub community technical reference: `https://github.com/cheparukhin/cgdoom-cg100/blob/main/docs/PLATFORM.md`
- Casio 2026 general catalog PDF (specs/memory): `https://www.casio.com/content/dam/casio/global/calculator/catalog/general-calculators-catalog.pdf`

## Candidate URLs not downloaded

`web_candidate_urls.json` contains 323 candidate image records gathered from e-Gadget, Casio
official pages, Planète Casio, Casio Japan, YouTube thumbnails, Reddit, Eddie's blog, kbin and
Cemetech. The web scraping subagent was wrapped up before image downloading per the "collect what
we have so far" instruction, so these are kept as a follow-up backlog rather than part of the 936.
