"""Create a new editable CapCut desktop project for pop!calc Day 4.

Project:  popCalc Day 4 - 23s Short
Tracks:   SHOTS (10 clean plates) / SCREEN UI OVERLAYS (7 RGBA MOVs) /
          CAPTIONS (12 native text clips) / VO / MUSIC / SFX (3 audio tracks)

Run after capcut_export.py and day4_audio.py. CapCut must be closed while editing
root_meta_info.json; the script backs it up first.
"""
from __future__ import annotations
import copy, json, os, shutil, time, uuid
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DRAFTS = Path.home() / "AppData" / "Local" / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
TEMPLATE = DRAFTS / "motogp battle 1"
NAME = "popCalc Day 4 - 23s Short"
OUT = DRAFTS / NAME
MEDIA_SRC = HERE / "capcut_media"
AUDIO_SRC = HERE / "audio"
FPS = 30
TOTAL_FRAMES = 690
DUR_US = 23_000_000


def uid():
    return str(uuid.uuid4()).upper()


def us(frames):
    return int(round(frames * 1_000_000 / FPS))


def norm_path(p: Path) -> str:
    return p.resolve().as_posix()


def rgb01(hexcol):
    h = hexcol.lstrip("#")
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


SHOTS = [
    ("01_calculator_mockup", 0, 114, "01  Calculator mock-up - type it in"),
    ("02a_lens_hero", 114, 168, "02a  CAD lens hero - pop-up"),
    ("02b_captured_photo", 168, 239, "02b  Camera added - sum captured as photo (mock-up + UI overlay)"),
    ("03a_photo_sits", 239, 292, "03a  Photo just sits there"),
    ("03b_chip_ai", 292, 332, "03b  Faster chip + AI - real PCB render"),
    ("03c_editable_text", 332, 408, "03c  Close-up: photo becomes editable text"),
    ("04a_cramped_screen", 408, 462, "04a  Close-up: photo + text + keyboard fight for space"),
    ("04b_highres_closeup", 462, 497, "04b  Match-cut: real CAD high-res display close-up"),
    ("04c_highres_device", 497, 546, "04c  Real CAD + high-res display - room for both"),
    ("05_payoff_hint", 546, 690, "05  Payoff - same page, scan, one hint, page returns"),
]
OVERLAYS = [
    ("ov_01_lcd_typing", 0, 114, "UI 01  LCD typing (mock-up screen)"),
    ("ov_02_captured_photo", 168, 292, "UI 02  Photo capture on small screen (mock-up)"),
    ("ov_03_recognized_text", 332, 408, "UI 03  Photo scan -> editable text (small screen)"),
    ("ov_04_cramped_editor", 408, 462, "UI 04  Cramped editor with keyboard (small screen)"),
    ("ov_05_highres_closeup", 462, 497, "UI 05  High-res editor close-up (real CAD display)"),
    ("ov_06_highres_device", 497, 546, "UI 06  High-res editor on device (real CAD display)"),
    ("ov_07_scan_and_hint", 546, 690, "UI 07  Payoff: capture -> one hint (real CAD display)"),
]
CAPTIONS = [
    (0.00, 1.33, "This is a calculator.", "#F4F8FF", 10.0),
    (1.36, 3.78, "It can do the maths —\nbut I still have to type it in.", "#F4F8FF", 6.6),
    (3.86, 5.56, "So I gave it a camera.", "#F4F8FF", 10.0),
    (5.76, 7.93, "No typing — it's a photo.", "#F4F8FF", 7.0),
    (7.98, 8.93, "Now it's got a photo.", "#F4F8FF", 9.6),
    (8.95, 10.43, "It still doesn't know\nwhat it says.", "#F4F8FF", 9.2),
    (10.47, 11.55, "Faster chip + AI,\nto read the handwriting.", "#F4F8FF", 9.2),
    (11.73, 13.57, "Now it's editable text.", "#F4F8FF", 9.8),
    (13.67, 15.37, "Except I can barely see\nwhat it read.", "#F4F8FF", 9.2),
    (15.48, 18.14, "High-res display.\nRoom for both.", "#F4F8FF", 9.2),
    (18.25, 19.57, "Same test. Same page.", "#F4F8FF", 9.2),
    (20.36, 22.96, "One hint: Multiply first.\n4 × 2 = 8.", "#7AFFC5", 7.4),
]


def main():
    if not MEDIA_SRC.joinpath("shots").is_dir() or not MEDIA_SRC.joinpath("overlays").is_dir():
        raise SystemExit("media missing; run capcut_export.py first")
    for _, _, _, _ in SHOTS:
        pass
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    media = OUT / "media"
    (media / "shots").mkdir(parents=True)
    (media / "overlays").mkdir(parents=True)
    (media / "audio").mkdir(parents=True)
    (media / "fonts").mkdir(parents=True)
    (media / "reference").mkdir(parents=True)

    # Copy the small CapCut support scaffolding (empty attachment/Resources folders etc.)
    # that the desktop app expects when it first opens a draft.
    for d in ("adjust_mask", "common_attachment", "matting", "qr_upload", "Resources", "smart_crop", "subdraft"):
        if (TEMPLATE / d).is_dir():
            shutil.copytree(TEMPLATE / d, OUT / d, dirs_exist_ok=True)
    for f in ("attachment_editing.json", "attachment_pc_common.json", "draft_agency_config.json", "draft_agency_info.json",
              "draft_biz_config.json", "key_value.json", "performance_opt_info.json"):
        if (TEMPLATE / f).is_file():
            shutil.copy2(TEMPLATE / f, OUT / f)

    # copy media
    for name, *_ in SHOTS:
        shutil.copy2(MEDIA_SRC / "shots" / (name + ".mp4"), media / "shots" / (name + ".mp4"))
    for name, *_ in OVERLAYS:
        shutil.copy2(MEDIA_SRC / "overlays" / (name + ".mov"), media / "overlays" / (name + ".mov"))
    for af in ("vo.wav", "music.wav", "sfx.wav", "mix_master.wav"):
        shutil.copy2(AUDIO_SRC / af, media / "audio" / af)
    shutil.copy2(r"C:\Windows\Fonts\segoeuib.ttf", media / "fonts" / "segoeuib.ttf")
    shutil.copy2(r"C:\Windows\Fonts\seguibl.ttf", media / "fonts" / "seguibl.ttf")
    ref = ROOT / "popcalc-day4-short.mp4"
    if ref.is_file():
        shutil.copy2(ref, media / "reference" / "popcalc-day4-short_baked.mp4")
    for extra in ("subtitles.srt", "captions.json"):
        p = ROOT / extra
        if p.is_file():
            shutil.copy2(p, media / "reference" / extra)

    # font paths inside project
    font_bold = "C:/Windows/Fonts/segoeuib.ttf"
    font_black = "C:/Windows/Fonts/seguibl.ttf"

    tpl = json.loads((TEMPLATE / "draft_content.json").read_text(encoding="utf-8"))
    dc = copy.deepcopy(tpl)
    mats = dc["materials"]
    now = int(time.time() * 1_000_000)

    # remap existing auxiliary material IDs (all arrays except texts/videos/audios)
    remap = {}
    for key, items in mats.items():
        if key in ("texts", "videos", "audios"):
            continue
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and "id" in item:
                    old = item["id"]; new = uid(); remap[old] = new; item["id"] = new
    for key in ("effects", "time_marks", "material_animations"):
        if key in mats:
            mats[key] = []
    for sp in mats.get("speeds", []):
        sp.update(speed=1.0, curve_speed=None)
    # template segment prototypes
    tpl_video_track = tpl["tracks"][0]
    tpl_video_seg = tpl_video_track["segments"][0]
    tpl_text_seg = next(t["segments"][0] for t in tpl["tracks"] if t.get("type") == "text")
    tpl_audio_seg = next(t["segments"][0] for t in tpl["tracks"] if t.get("type") == "audio")

    def map_refs(refs):
        return [remap[r] for r in refs if r in remap]

    # ---------------- video materials ----------------
    vid_src = mats["videos"][0]
    videos = []
    def clone_video(path: Path, dur_us, name, w=1080, h=1920, has_audio=False):
        v = copy.deepcopy(vid_src)
        v["id"] = uid(); v["duration"] = dur_us; v["path"] = norm_path(path); v["media_path"] = ""
        v["material_name"] = name; v["width"] = w; v["height"] = h; v["has_audio"] = has_audio
        if "local_material_id" in v: v["local_material_id"] = uid().lower()
        v["check_flag"] = 0
        # make sure RGB source is treated as ordinary footage with no inherited effects
        if "extra_info" in v: v["extra_info"] = ""
        videos.append(v); return v

    shot_mats = []
    for name, f0, f1, desc in SHOTS:
        p = media / "shots" / (name + ".mp4")
        shot_mats.append((clone_video(p, us(f1 - f0), name + ".mp4"), f0, f1, desc))
    overlay_mats = []
    for name, f0, f1, desc in OVERLAYS:
        p = media / "overlays" / (name + ".mov")
        overlay_mats.append((clone_video(p, us(f1 - f0), name + ".mov"), f0, f1, desc))
    mats["videos"] = [v for v, *_ in shot_mats] + [v for v, *_ in overlay_mats]

    # ---------------- audio materials ----------------
    aud_src = mats["audios"][0]
    audios = []
    def clone_audio(path: Path, name, dur_us=DUR_US):
        a = copy.deepcopy(aud_src)
        a["id"] = uid(); a["type"] = "extract_music"; a["name"] = name
        a["duration"] = dur_us; a["path"] = norm_path(path); a["check_flag"] = 1
        a["local_material_id"] = uid().lower(); a["music_id"] = uid().lower()
        if "extra_info" in a: a["extra_info"] = ""
        audios.append(a); return a
    aud_vo = clone_audio(media / "audio" / "vo.wav", "VO - ElevenLabs Liam (retimed).wav")
    aud_music = clone_audio(media / "audio" / "music.wav", "Music - original 23s bed.wav")
    aud_sfx = clone_audio(media / "audio" / "sfx.wav", "SFX - clicks, shutter, chimes.wav")
    mats["audios"] = audios

    # ---------------- text materials ----------------
    txt_src = mats["texts"][0]
    texts = []
    def make_text(text, color_hex, font_size, desc="", font_path=font_bold):
        t = copy.deepcopy(txt_src)
        t["id"] = uid()
        style = {
            "fill": {"content": {"render_type": "solid", "solid": {"color": rgb01(color_hex), "alpha": 1.0}}, "alpha": 1.0},
            "font": {"path": font_path, "id": ""},
            "size": float(font_size),
            "bold": True,
            "italic": False,
            "range": [0, len(text.encode("utf-16-le")) // 2],
        }
        content = {"text": text, "styles": [style]}
        t["content"] = json.dumps(content, ensure_ascii=False)
        t["base_content"] = ""
        t["font_size"] = float(font_size)
        t["text_size"] = int(round(font_size * 4))
        t["font_path"] = font_path
        t["font_name"] = ""
        t["font_title"] = "none"
        t["fonts"] = []
        t["font_resource_id"] = ""
        t["font_id"] = ""
        t["text_color"] = color_hex
        t["text_alpha"] = 1.0
        t["global_alpha"] = 1.0
        t["alignment"] = 1
        t["line_feed"] = 1
        t["line_spacing"] = 0.0
        t["letter_spacing"] = 0.0
        t["bold_width"] = 0.0
        t["has_shadow"] = True
        t["shadow_color"] = "#000000"
        t["shadow_alpha"] = 0.55
        t["shadow_smoothing"] = 0.45
        t["shadow_distance"] = 4.0
        t["shadow_angle"] = -45.0
        t["shadow_point"] = {"x": 0.7071067811865476, "y": -0.7071067811865476}
        t["border_alpha"] = 0.0
        t["border_width"] = 0.0
        t["background_alpha"] = 0.0
        t["background_style"] = 0
        t["use_effect_default_color"] = False
        t["line_max_width"] = 0.94
        t["force_apply_line_max_width"] = False
        t["is_rich_text"] = False
        texts.append(t); return t

    cap_mats = []
    for i, (t0, t1, text, col, size) in enumerate(CAPTIONS):
        cap_mats.append((make_text(text, col, size, font_path=font_bold), t0, t1, text))
    mats["texts"] = [m for m, *_ in cap_mats]

    # ---------------- segments & tracks ----------------
    def base_seg(proto, mat_id, start_f, end_f, ridx, tridx, transform=None, scale=1.0, volume=0.0, is_text=False):
        s = copy.deepcopy(proto)
        s["id"] = uid()
        dur = us(end_f - start_f)
        s["material_id"] = mat_id
        if is_text:
            s["source_timerange"] = None
        else:
            s["source_timerange"] = {"start": 0, "duration": dur}
        s["target_timerange"] = {"start": us(start_f), "duration": dur}
        s["render_timerange"] = {"start": 0, "duration": 0}
        s["speed"] = 1.0
        s["reverse"] = False
        s["is_loop"] = False
        s["volume"] = volume
        s["last_nonzero_volume"] = volume
        s["render_index"] = ridx
        s["track_render_index"] = tridx
        s["extra_material_refs"] = [] if is_text else map_refs(s.get("extra_material_refs", []))
        s["common_keyframes"] = []
        s["keyframe_refs"] = []
        s["keyframe_refs"] = []
        cl = copy.deepcopy(s.get("clip") or {})
        cl["scale"] = {"x": scale, "y": scale}
        cl["rotation"] = 0.0
        cl["rotation3d"] = []
        cl["transform"] = {"x": 0.0 if transform is None else transform[0], "y": 0.0 if transform is None else transform[1]}
        cl["flip"] = {"vertical": False, "horizontal": False}
        cl["alpha"] = 1.0
        s["clip"] = cl
        s["uniform_scale"] = {"on": True, "value": 1.0}
        return s

    tracks = []
    # 1. SHOTS
    segs = []
    for v, f0, f1, desc in shot_mats:
        s = base_seg(tpl_video_seg, v["id"], f0, f1, 0, 0, (0.0, 0.0), 1.0, 0.0)
        s["desc"] = desc
        segs.append(s)
    tracks.append({"id": uid(), "type": "video", "flag": 0, "attribute": 0, "name": "SHOTS - clean plates", "is_default_name": False, "segments": segs})
    # 2. SCREEN UI OVERLAYS (overlay video track, flag 2 as in CapCut overlay drafts)
    segs = []
    for v, f0, f1, desc in overlay_mats:
        s = base_seg(tpl_video_seg, v["id"], f0, f1, 1, 1, (0.0, 0.0), 1.0, 0.0)
        s["desc"] = desc
        segs.append(s)
    tracks.append({"id": uid(), "type": "video", "flag": 2, "attribute": 0, "name": "SCREEN UI OVERLAYS - simulated UI (alpha MOV)", "is_default_name": False, "segments": segs})
    # 3. CAPTIONS text track
    segs = []
    for i, (m, t0, t1, text) in enumerate(cap_mats):
        s = base_seg(tpl_text_seg, m["id"], t0 * FPS, t1 * FPS, 14000 + i, 2, (0.0, -0.505), 1.0, 1.0, is_text=True)
        s["desc"] = "CAPTION %02d" % (i + 1)
        segs.append(s)
    # sort and fix frame boundaries exact: source uses float frame indices
    tracks.append({"id": uid(), "type": "text", "flag": 1, "attribute": 0, "name": "CAPTIONS - edit text here", "is_default_name": False, "segments": segs})
    # 4-6. audio tracks
    for aud, label, tridx, ridx in [(aud_vo, "AUDIO - VO (ElevenLabs Liam)", 3, 0), (aud_music, "AUDIO - Music bed", 4, 0), (aud_sfx, "AUDIO - SFX (clicks, shutter, hints)", 5, 0)]:
        s = base_seg(tpl_audio_seg, aud["id"], 0, TOTAL_FRAMES, ridx, tridx, None, 1.0, 1.0)
        s["source_timerange"] = {"start": 0, "duration": DUR_US}
        tracks.append({"id": uid(), "type": "audio", "flag": 1, "attribute": 0, "name": label, "is_default_name": False, "segments": [s]})

    dc["tracks"] = tracks
    dc["id"] = uid()
    dc["name"] = NAME
    dc["duration"] = DUR_US
    dc["fps"] = float(FPS)
    dc["canvas_config"] = {"ratio": "custom", "width": 1080, "height": 1920, "background": None}
    dc["create_time"] = now
    dc["update_time"] = now
    dc["keyframe_graph_list"] = []
    if "config" in dc:
        dc["config"]["video_mute"] = False
    dc["mutable_config"] = dc.get("mutable_config", "")
    # save (compact like CapCut's own files)
    def save(path: Path, obj):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    save(OUT / "draft_content.json", dc)
    save(OUT / "draft_content.json.bak", dc)

    # Timelines/project.json + timeline_layout.json
    proj = json.loads((TEMPLATE / "Timelines" / "project.json").read_text(encoding="utf-8"))
    proj.update(id=uid(), main_timeline_id=dc["id"], create_time=now, update_time=now)
    if "timelines" in proj and proj["timelines"]:
        proj["timelines"] = [dict(proj["timelines"][0], id=dc["id"], create_time=now, update_time=now)]
    save(OUT / "Timelines" / "project.json", proj)
    tdir = OUT / "Timelines" / dc["id"]
    tdir.mkdir(parents=True, exist_ok=True)
    # Mirror the per-timeline support files the app creates; attachments are optional but help it open first time.
    tpl_tl = next((p for p in (TEMPLATE / "Timelines").iterdir() if p.is_dir() and (p / "draft_content.json").is_file()), None)
    if tpl_tl is not None:
        for d in ("attachment", "common_attachment"):
            if (tpl_tl / d).is_dir():
                shutil.copytree(tpl_tl / d, tdir / d, dirs_exist_ok=True)
        for f in ("attachment_editing.json", "attachment_pc_common.json", "template.tmp"):
            if (tpl_tl / f).is_file():
                shutil.copy2(tpl_tl / f, tdir / f)
    save(tdir / "project.json", proj)
    save(tdir / "draft_content.json", dc)
    save(tdir / "draft_content.json.bak", dc)
    save(tdir / "template-2.tmp", dc)
    (OUT / "template-2.tmp").write_text((OUT / "draft_content.json").read_text(encoding="utf-8"), encoding="utf-8")
    layout = json.loads((TEMPLATE / "timeline_layout.json").read_text(encoding="utf-8"))
    if "dockItems" in layout and layout["dockItems"]:
        layout["dockItems"][0]["timelineIds"] = [dc["id"]]
    save(OUT / "timeline_layout.json", layout)

    # draft_meta_info.json
    meta = json.loads((TEMPLATE / "draft_meta_info.json").read_text(encoding="utf-8"))
    draft_id = uid()
    assets = meta["draft_materials"][0]
    tpl_rows = assets["value"]
    video_rows_proto = next(r for r in tpl_rows if r.get("metetype") == "video")
    audio_rows_proto = next(r for r in tpl_rows if r.get("metetype") == "music")
    rows = []
    for v in mats["videos"]:
        row = copy.deepcopy(video_rows_proto)
        row.update(id=v.get("local_material_id", uid().lower()), file_Path=v["path"], extra_info=Path(v["path"]).name,
                   duration=v["duration"], create_time=now // 1_000_000, import_time=now // 1_000_000, import_time_ms=now,
                   width=1080, height=1920, roughcut_time_range={"start": 0, "duration": v["duration"]})
        rows.append(row)
    for a in mats["audios"]:
        row = copy.deepcopy(audio_rows_proto)
        row.update(id=a.get("local_material_id", uid().lower()), file_Path=a["path"], extra_info=Path(a["path"]).name,
                   duration=a["duration"], create_time=now // 1_000_000, import_time=now // 1_000_000, import_time_ms=now,
                   width=0, height=0, roughcut_time_range={"start": 0, "duration": a["duration"]})
        rows.append(row)
    assets["value"] = rows
    for a in meta.get("draft_materials", [])[1:]:
        a["value"] = []
    total_size = sum(Path(v["path"]).stat().st_size for v in mats["videos"]) + sum(Path(a["path"]).stat().st_size for a in mats["audios"])
    meta.update(draft_name=NAME, draft_fold_path=norm_path(OUT), draft_root_path=str(DRAFTS), draft_id=draft_id,
                draft_cover="draft_cover.jpg", tm_duration=DUR_US, tm_draft_create=now, tm_draft_modified=now,
                draft_timeline_materials_size_=total_size)
    save(OUT / "draft_meta_info.json", meta)

    store = json.loads((TEMPLATE / "draft_virtual_store.json").read_text(encoding="utf-8"))
    try:
        store["draft_virtual_store"][1]["value"] = [{"child_id": r["id"], "parent_id": ""} for r in rows]
    except Exception:
        pass
    save(OUT / "draft_virtual_store.json", store)
    (OUT / "draft_settings").write_text(
        f"[General]\ncustom_ratio_height=1920\ncustom_ratio_width=1080\ndraft_create_time={now // 1_000_000}\ndraft_last_edit_time={now // 1_000_000}\ntimeline_use_auto_beats=false\n",
        encoding="utf-8")

    # cover frame from master around 21.6 s / fallback first still
    cover = OUT / "draft_cover.jpg"
    if ref.is_file():
        os.system(f'ffmpeg -v error -y -ss 21.60 -i "{ref}" -frames:v 1 -q:v 2 "{cover}"')
    if not cover.is_file():
        Image.new("RGB", (1080, 1920), (7, 18, 35)).save(cover, quality=92)

    # root_meta_info entry
    rootp = DRAFTS / "root_meta_info.json"
    backup = HERE / "root_meta_info.before_day4.json"
    if not backup.is_file():
        shutil.copy2(rootp, backup)
    root = json.loads(rootp.read_text(encoding="utf-8"))
    store_list = root["all_draft_store"]
    proto = next(e for e in store_list if e.get("draft_name") == "Track Invaders - Master Cut")
    entry = copy.deepcopy(proto)
    entry.update(
        draft_cover=norm_path(cover),
        draft_fold_path=norm_path(OUT),
        draft_id=draft_id,
        draft_json_file=norm_path(OUT / "draft_content.json"),
        draft_name=NAME,
        draft_root_path=str(DRAFTS),
        draft_timeline_materials_size=total_size,
        streaming_edit_draft_ready=True,
        tm_draft_create=now, tm_draft_modified=now, tm_duration=DUR_US,
    )
    store_list = [e for e in store_list if e.get("draft_name") != NAME] + [entry]
    root["all_draft_store"] = store_list
    # keep draft_ids numeric if it was numeric; CapCut treats it as a version counter and will refresh on save
    rootp.write_text(json.dumps(root, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # human handoff notes
    manifest = {
        "project_name": NAME,
        "draft_folder": str(OUT),
        "duration_seconds": 23.0, "fps": 30, "resolution": [1080, 1920],
        "tracks_bottom_to_top": [
            {"name": "SHOTS - clean plates", "clips": [{"name": n, "start": f0 / FPS, "end": f1 / FPS, "desc": d} for n, f0, f1, d in SHOTS]},
            {"name": "SCREEN UI OVERLAYS (alpha MOV)", "clips": [{"name": n, "start": f0 / FPS, "end": f1 / FPS, "desc": d} for n, f0, f1, d in OVERLAYS]},
            {"name": "CAPTIONS (native CapCut text)", "clips": [{"start": t0, "end": t1, "text": tx} for t0, t1, tx, _, _ in CAPTIONS]},
            {"name": "AUDIO - VO", "file": "media/audio/vo.wav"},
            {"name": "AUDIO - Music bed", "file": "media/audio/music.wav"},
            {"name": "AUDIO - SFX", "file": "media/audio/sfx.wav"},
        ],
        "notes": "Simulated UI only. Mock-up used for earlier steps; final device is the actual CAD assembly. See README.md.",
    }
    (OUT / "timeline_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "timeline_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("CapCut project written:", OUT)


if __name__ == "__main__":
    main()




