# pop!calc — Day 4 Short (revised cut)

**“This is a calculator…” → camera → AI → high-res display → one hint.**

[![preview](preview/poster.jpg)](popcalc-day4-short.mp4)

| | |
|---|---|
| **Final render** | [`popcalc-day4-short.mp4`](popcalc-day4-short.mp4) |
| **Format** | 1080 × 1920 (9:16), 30 fps, **23.000 s** (690 frames) |
| **Codec / audio** | H.264 High, yuv420p, AAC 48 kHz stereo, −15.1 LUFS integrated, −2.6 dBFS true peak |
| **Editable CapCut project** | `C:\Users\michael\AppData\Local\CapCut\User Data\Projects\com.lveditor.draft\popCalc Day 4 - 23s Short` |
| **Portable project copy** | [`popCalc-Day4-portable.zip`](popCalc-Day4-portable.zip) |
| **Edit notes / sources** | this folder (`source/`, `subtitles.srt`, `captions.json`, `timeline_manifest.json`) |

### Revision notes (latest pass)

- **Human finger removed.** The opening now uses a small, clean amber tap marker (dot + ring) that moves from the page to the keys, with press ripples and the LCD typing `3`, `+`, `4`, `×`. No hand, arm, nail or skin graphics remain.
- **Real camera from the model.** The drawn blue/purple iris overlay is gone. The lens shots now render the **actual Waveshare OV5647 camera lens stack extracted from `popcalc.glb`** (barrel, rings, optical glass, centre element) and carried on the real 8 mm pop-up camera carriage. The same real lens is visible on the popped camera in the main framing of the mock-up and the finished CAD body.
- **On-screen status chips removed.** `MOCK-UP`, `CAD · POP-UP CAMERA`, `CAD + SIMULATED UI` and `earlier body = mock-up` are all gone. The top bar now carries only the small **DAY 4** pill and the four progress ticks. The only other labels left are the small `FASTER CHIP` / `AI` chips and the small `PCB CAD RENDER` note inside the 1.3 s chip panel.

No credits were purchased, no extra ElevenLabs plan was bought, and nothing was published.

---

## What the Short does

One sum on one piece of paper: **3 + 4 × 2**. The same framing carries each upgrade; the film only cuts in close for the lens and the screens, then returns to the opening framing for the payoff.

| Time | Beat | Picture | Caption (also in `subtitles.srt`) |
|---|---|---|---|
| 0.00–1.33 | Ordinary calculator | Plain grey scientific-calculator mock-up + paper already in frame. No title card. LCD starts at `0`. | This is a calculator. |
| 1.36–3.80 | Friction | Amber tap marker moves from the paper to the keys; presses `3`, `+`, `4`, `×`; LCD slowly types it in. | It can do the maths — but I still have to type it in. |
| 3.80–5.60 | Add a camera | Match-cut to the **real CAD pop-up camera** + real OV5647 lens rising out of the case and landing. | So I gave it a camera. |
| 5.60–7.97 | Captured | Back to the same framing; the same paper is now a photo on the small screen. | No typing — it's a photo. |
| 7.97–9.73 | Next problem | Photo sits on the small screen, still just pixels. | Now it's got a photo. / It still doesn't know what it says. |
| 9.73–11.07 | Add a faster chip + AI | Brief shot of the actual project PCB render (processor), then cut in to the small screen. | Faster chip + AI, to read the handwriting. |
| 11.07–13.60 | Photo → text | Close-up of small screen: scan sweep, then the same sum appears as **editable text** (`3 + 4 × 2`) with a caret. | Now it's editable text. |
| 13.60–15.40 | Next problem | The editor/keyboard opens on the small screen: photo, text and keyboard fight for room; `× 2` is clipped. | Except I can barely see what it read. |
| 15.40–18.20 | High-res display | Match-cut (same screen rectangle, 900×506 px) to the **actual CAD pop!calc display**; the same photo + text reflow with room for both. Hard cut back to the original framing with the real CAD body. | High-res display. / Room for both. |
| 18.20–23.00 | Same test / one hint / loop | Same test with the actual CAD body and same page. Page lifts toward the pop-up camera, scan sweep + shutter, **“Multiply first: 4 × 2 = 8.”** lands on the mint hint card. Paper returns to its opening position. No follow card. | Same test. Same page. / One hint: Multiply first. 4 × 2 = 8. |

Frame-accurate cut list is in `timeline_manifest.json`.

---

## Assets and honest status

This Short is built from the real project assets, with the proposed behaviour shown as a **simulation** — no working prototype was claimed or shown as filmed hardware.

- **Actual CAD used:** `firmware/model3d/popcalc.glb` — exported from the cloud Fusion assembly **pop!calc V7 - Complete Parametric Calculator** with the KiCad Rev2 Direct board merged in. Used for:
  - the final pop!calc body in the original framing;
  - the pop-up camera carriage and its 8 mm rise;
  - the real Waveshare OV5647 lens stack;
  - the orthographic display close-up at the match-cut.
- **Real camera lens:** `popcalc.glb` merges the camera carriage parts into one graphite material and nests the lens elements just behind the opaque outer face. `source/blender/real_lens.py` splits a duplicate of the real `cam_moving` mesh into loose parts, selects the **9 actual circular lens/barrel parts** already in the model (counts 2602, 2494, 352, 143, 128, 221, 309, 94, 163 vertices), applies lens materials to them, and mounts those same vertices on the front face of the pop-up camera cap so the lens is visible in the hero shot and main framing. No lens geometry is procedurally authored; it is the model's own optical stack repositioned for visibility. The opaque front cover discs (270 / 323 / 320) are omitted so the inner barrel rings and glass are visible.
- **Real assembly inspected via Fusion MCP (read-only):** read-only script queries listed the 11 root occurrences (enclosure/service hardware, 49-key keypad, pop-up camera retracted, speaker/seal, battery fit, Rev2 Direct populated board, Hirose flex, Focus panel, two flexes, black display surround), and inside the camera: Waveshare OV5647 camera module, camera cap, acrylic cover, guide rods, coupler, motor/gearbox. Extra standard views were captured. See `source/reference/fusion_mcp/`. No geometry, parameters, or files were modified or saved in Fusion; viewport orientation was changed only to take the reference screenshots (not saved to the design).
- **PCB shot:** `source/reference/pcb_render_day1_frame0380.png` — an existing Day-1 render of the project’s KiCad board. It is on screen for ~1.3 s; the small `PCB CAD RENDER` tag remains inside that panel.
- **Earlier steps are mock-ups:** the plain calculator, its LCD, and the “small screen” editor are a Blender-built generic mock-up plus proposed UI. The on-screen `MOCK-UP` / `CAD + SIMULATED UI` chips were removed in this revision at the user's request; this README records the status of every element instead.
- **Simulated UI:** every on-screen interface (LCD typing, photo view, OCR scan, editable text, cramped editor, spacious editor, hint card) is proposed UI drawn for this film, not firmware output.
- **Motion graphics:** the paper card, amber tap marker, scan sweeps, glow and chime graphics are compositing/motion-graphics elements.

---

## Voice-over, music and sound

- **VO:** ElevenLabs Text-to-Speech, voice **Liam — Energetic, Social Media Creator** (same voice as Day 3), generated in **Microsoft Edge** using the existing signed-in session. One take (`source/audio/vo_elevenlabs_liam.mp3`, 23.405 s) was generated; `source/day4_audio.py` splits it at its natural silences and retimes each phrase to picture with `atempo`. No plan, top-up or extra credits were purchased.
- **Music:** original 23 s underscore synthesised in `day4_audio.py` (no stock/third-party track).
- **SFX:** synthesised clicks, lens servo, shutter, chimes, whooshes and paper tap in `day4_audio.py`.
- **Stems:** `source/audio/vo.wav`, `music.wav`, `sfx.wav` (each 23.000 s, 48 kHz stereo) and `mix_master.wav` / `mix.wav`. These are the three audio tracks in CapCut.
- **Mix:** voice active RMS ≈ 0.116; music bed ≈ 0.015; SFX ≈ 0.010 during speech; master loudness −15.1 LUFS, true peak −2.6 dBFS.

VO timing used in the cut:

| Phrase | Starts | Ends |
|---|---|---|
| This is a calculator. | 0.12 | 1.38 |
| It can do the maths, but I still have to type it in. | 1.36 | 3.75 |
| So I gave it a camera. | 3.90 | 5.23 |
| Now it's got a photo. | 8.00 | 8.97 |
| It still doesn't know what it says. | 9.08 | 10.47 |
| So I added a faster chip and AI, to read the handwriting. | 10.52 | 13.55 |
| Except I can barely see what it read. | 13.68 | 15.39 |
| So I gave it the high-res screen. | 15.85 | 17.64 |
| Same test. | 18.30 | 19.01 |
| One hint: | 19.55 | 20.07 |
| multiply first, four times two is eight. | 20.22 | 22.79 |

---

## CapCut project (editable)

Opened and checked in **CapCut desktop 9.9.0.4252** (home card, six tracks, RGBA screen overlays and native captions aligned in preview). Rebuilt for this revision and re-opened in CapCut to confirm the updated shots/overlays and captions.

- **Location:** `C:\Users\michael\AppData\Local\CapCut\User Data\Projects\com.lveditor.draft\popCalc Day 4 - 23s Short`
- Extract the portable archive into the CapCut drafts folder. Relink media if your installation requests it.
- **Format:** 1080×1920, 30 fps, 23.000 s, custom 9:16 canvas.

Tracks, bottom → top:

| # | Track | Contents |
|---|---|---|
| 1 | **SHOTS - clean plates** | 10 separate H.264 shot clips (background, real CAD / mock-up renders, paper, amber tap marker, scrim and `DAY 4` pill/ticks; **no screen UI, no captions, no audio**). Trim, reorder, replace or regrade individually. |
| 2 | **SCREEN UI OVERLAYS - simulated UI (alpha MOV)** | 7 QuickTime Animation RGBA `.mov` clips (empty gaps over the lens hero and chip shot). These contain only the simulated UI warped/matched to the screen. Toggle, slide, or replace without touching the shots. |
| 3 | **CAPTIONS - edit text here** | 12 native CapCut text clips in Segoe UI Bold, centred near the lower third. Fully editable text, timing, size and colour (white, last hint caption mint). |
| 4 | **AUDIO - VO (ElevenLabs Liam)** | `media/audio/vo.wav`, 23 s, retimed VO stem. |
| 5 | **AUDIO - Music bed** | `media/audio/music.wav`, 23 s, original bed. |
| 6 | **AUDIO - SFX (clicks, shutter, hints)** | `media/audio/sfx.wav`, 23 s, clicks/shutter/chimes. |

Shot durations in frames (30 fps): `01_calculator_mockup` 114 · `02a_lens_hero` 54 · `02b_captured_photo` 71 · `03a_photo_sits` 53 · `03b_chip_ai` 40 · `03c_editable_text` 76 · `04a_cramped_screen` 54 · `04b_highres_closeup` 35 · `04c_highres_device` 49 · `05_payoff_hint` 144 = **690 frames**.

Notes for tweaking:
- If you move the timing of a shot, move the matching overlay clip and caption clip with it. Overlay clips start at 0.000, 5.600, 11.067, 13.600, 15.400, 16.567 and 18.200 s.
- The baked reference is in `media/reference/popcalc-day4-short_baked.mp4`; `subtitles.srt` and `captions.json` are also in that folder.
- `DAY 4` and the stage ticks are baked into the shot plates; there are no status chips to edit. Edit the top bar by re-rendering the plates from `source/day4_comp.py`.
- The archive omits Windows fonts. Use locally installed Segoe UI Bold and Black or substitute a font you have available.

---

## Project tree

```
popCalc-Day4/
├─ popcalc-day4-short.mp4          final 1080×1920, 23.0 s render
├─ subtitles.srt / captions.json    captions with exact timings
├─ timeline_manifest.json           frame/seconds manifest for the CapCut edit
├─ popCalc-Day4-portable.zip   portable backup of the CapCut draft
├─ preview/
│  ├─ poster.jpg                    cover frame at 21.0 s
│  ├─ phone_contact_sheet.jpg       2 fps contact sheet, 180×320 tiles
│  ├─ hint_at_phone_size_390px.jpg  phone-width readability check
│  └─ end_frame.jpg                 clean end frame (hint + paper back in slot)
└─ source/
   ├─ day4_comp.py                  final frame compositor (scenes, captions, timing)
   ├─ day4_ui.py                    simulated UI screens
   ├─ day4_audio.py                 VO retime, original score, SFX, stems & master
   ├─ capcut_export.py              clean shot plates + RGBA screen-overlay MOVs
   ├─ make_capcut_project.py        builds the editable CapCut draft
   ├─ blender/
   │  ├─ real_lens.py               real OV5647 lens stack extraction/mounting from popcalc.glb
   │  ├─ render_main_assets.py      main CAD + mock-up + close-up renders + quads.json
   │  └─ render_lens_hero.py        54-frame lens hero render + lens_quads.json
   ├─ renders/                      Blender/Eevee renders, lens frames, quads.json, lens_quads.json
   ├─ ui/                           paper_sum.png (+ old unused lens_glass.png from previous pass)
   ├─ audio/                        ElevenLabs take, VO/music/SFX stems, mix
   ├─ capcut_media/                 shots/, overlays/, audio/ source media for CapCut
   └─ reference/                    Fusion MCP read-only captures, PCB render, Day 3 style frame
```

### Rebuild (if you want to tweak from source)

```powershell
# 0. Blender renders (Blender 5.3; ~7 s import)
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --python D:\GitHub\pop-calc\popCalc-Day4\source\blender\render_main_assets.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --python D:\GitHub\pop-calc\popCalc-Day4\source\blender\render_lens_hero.py
# 1. audio (VO source is source/audio/vo_elevenlabs_liam.mp3)
python D:\GitHub\pop-calc\popCalc-Day4\source\day4_audio.py
# 2. final reference MP4
python D:\GitHub\pop-calc\popCalc-Day4\source\day4_comp.py render
# 3. editable CapCut media + draft (close CapCut while rebuilding the draft)
python D:\GitHub\pop-calc\popCalc-Day4\source\capcut_export.py all
python D:\GitHub\pop-calc\popCalc-Day4\source\make_capcut_project.py
```

---

## QC performed on the final render

- **Container check:** 1080×1920, H.264 yuv420p, 30/1 fps, 690 frames, AAC 48 kHz stereo, duration 23.000 s.
- **Muted, phone scale:** reviewed a 2 fps contact sheet at 180×320 tiles and full frames at 390 px phone width. Without the finger and without status chips, each cause is still clear: amber tap marker + typing → real camera lens rising → photo → chip shot → editable text → cramped screen → high-res room-for-both → scan → mint hint.
- **Revision checks:** no hand/finger pixels remain; lens hero and main framing show the real lens geometry (no 2D iris overlay); no `MOCK-UP` or `CAD + SIMULATED UI` text (or sub-label) appears in any frame.
- **Hint readability:** checked at 390 px phone width: on-device hint text and the large lower caption are both readable without pausing; caption holds 20.36–22.96 s, hint card is complete by 20.34 s and stays until the last frame.
- **Sound check (file analysis):** audio unchanged from the approved pass — integrated loudness −15.1 LUFS, LRA 4.1 LU, true peak −2.6 dBFS; VO segments placed at intended beats without overlap.
- **Loop / ending:** final 0.5 s returns the paper to the exact opening slot, leaves the hint on the actual CAD display and the `DAY 4` framing in place; no “follow for more” card.
- **CapCut validation:** re-opened in CapCut 9.9 with the rebuilt media; six tracks present, native captions and RGBA screen overlays display correctly.

No publishing, posting, or purchases were made.
