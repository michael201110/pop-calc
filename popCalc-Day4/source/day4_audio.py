"""Build VO edit, music bed and SFX stems for pop!calc Day 4 (23.0 s, 48 kHz stereo).

VO source: ElevenLabs Text-to-Speech, voice "Liam - Energetic, Social Media Creator",
generated in Edge (see README). This script splits the single take at its natural
silences, retimes each phrase to picture, and mixes it with an original score/SFX bed.
"""
from __future__ import annotations
import math, os, shutil, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AUDIO = os.path.join(HERE, "audio")
os.makedirs(AUDIO, exist_ok=True)
SR = 48000
DUR = 23.0
NS = int(SR * DUR)
VO_SRC = os.path.join(AUDIO, "vo_elevenlabs_liam.mp3")
TMP_SRC = r"C:\Users\michael\AppData\Local\Temp\opencode\vo_day4_take1.mp3"
if not os.path.isfile(VO_SRC) and os.path.isfile(TMP_SRC):
    shutil.copy2(TMP_SRC, VO_SRC)

# (src_start, src_end, atempo, timeline_start)
VO_SEGMENTS = [
    ("S01_this_is_a_calculator", 0.02, 1.35, 1.05, 0.12),
    ("S02_type_it_in", 1.53, 4.52, 1.21, 1.36),
    ("S03_gave_it_a_camera", 4.80, 6.27, 1.08, 3.90),
    ("S04_now_it_has_a_photo", 6.50, 7.64, 1.10, 8.00),
    ("S05_doesnt_know_what_it_says", 7.93, 9.72, 1.24, 9.08),
    ("S06_faster_chip_and_ai", 9.92, 13.55, 1.18, 10.52),
    ("S07_barely_see", 13.79, 15.81, 1.17, 13.68),
    ("S08_high_res_screen", 16.04, 18.09, 1.12, 15.85),
    ("S09_same_test", 18.48, 19.27, 1.06, 18.30),
    ("S10_one_hint", 19.53, 20.14, 1.08, 19.55),
    ("S11_multiply_first", 20.39, 23.42, 1.12, 20.22),
]


def run(cmd):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def load_audio(path, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if af:
        cmd += ["-af", af]
    cmd += ["-ar", str(SR), "-ac", "1", "-f", "f32le", "-"]
    raw = run(cmd).stdout
    return np.frombuffer(raw, "<f4").copy()


def save_wav(path, data, sr=SR):
    data = np.clip(data, -0.98, 0.98)
    pcm = (data * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setparams((data.shape[1] if data.ndim > 1 else 1, 2, sr, 0, "NONE", ""))
        w.writeframes(pcm.tobytes())


def smooth(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def build_vo():
    voice = np.zeros(NS, dtype=np.float32)
    report = []
    for name, s0, s1, tempo, at in VO_SEGMENTS:
        af = (f"atrim=start={s0}:end={s1},asetpts=PTS-STARTPTS,atempo={tempo},"
              f"highpass=f=78,acompressor=threshold=0.035:ratio=3:attack=4:release=85")
        x = load_audio(VO_SRC, af)
        # trim leading/trailing near-silence (keep 12 ms pads)
        env = np.abs(x)
        thr = max(0.004, env.max() * 0.02)
        idx = np.where(env > thr)[0]
        if len(idx):
            a = max(0, idx[0] - int(0.012 * SR)); b = min(len(x), idx[-1] + int(0.03 * SR))
            x = x[a:b]
        # fades
        fi = min(len(x), int(0.012 * SR)); fo = min(len(x), int(0.035 * SR))
        x[:fi] *= np.linspace(0, 1, fi) ** 1.0
        x[-fo:] *= np.linspace(1, 0, fo) ** 1.3
        # level match by percentile RMS (each phrase sits around the same loudness)
        rms = np.sqrt(np.mean(x ** 2) + 1e-12)
        target = 0.100
        g = min(5.5, target / rms)
        x = x * g
        # gentle saturation limiter
        x = np.tanh(x * 1.03) * 0.94
        j = int(at * SR)
        n = min(len(x), NS - j)
        if n > 0:
            voice[j:j + n] += x[:n]
            report.append((name, round(at, 2), round((at + n / SR), 2), round(float(np.sqrt(np.mean(x[:n] ** 2))), 3)))
    # global gentle fades/limit
    voice = np.clip(voice, -0.94, 0.94)
    return voice, report


def tone_stereo(t_start, midi, dur, amp, pan=0.0, kind="pluck", attack=0.008, release=0.08):
    n = int(SR * dur)
    t = np.arange(n) / SR
    freq = 440.0 * 2 ** ((midi - 69) / 12.0)
    w = 2 * math.pi * freq * t
    if kind == "pad":
        v = (np.sin(w + 0.25 * np.sin(w * 0.5) * np.exp(-t * 2.0)) + 0.28 * np.sin(w * 1.006 + 0.5) + 0.14 * np.sin(w * 2.0 + 1.1))
        env = (1 - np.exp(-t / 0.55)) * np.exp(-t / (dur * 0.95))
    elif kind == "bell":
        v = np.sin(w) + 0.32 * np.sin(w * 2.76) * np.exp(-t * 6) + 0.12 * np.sin(w * 5.4) * np.exp(-t * 11)
        env = np.exp(-t * (4.2 / max(0.3, dur))) * (1 - np.exp(-t / 0.004))
    else:
        v = np.sin(w + 0.35 * np.exp(-t * 10) * np.sin(2 * w)) + 0.19 * np.sin(2 * w + 0.2) * np.exp(-t * 3.5)
        env = np.exp(-t * (4.6 / max(0.25, dur))) * (1 - np.exp(-t / attack))
    v = v * env * amp
    a = int(attack * SR); r = int(min(release, dur * 0.4) * SR)
    if a > 1: v[:a] *= np.linspace(0, 1, a)
    if r > 1: v[-r:] *= np.linspace(1, 0, r) ** 1.4
    st = np.zeros((n, 2), dtype=np.float32)
    st[:, 0] = v * (1 - pan) * 0.5 + v * 0.5
    st[:, 1] = v * (1 + pan) * 0.5 + v * 0.5
    return t_start, st


def add_event(buf, t_start, stereo):
    j = int(t_start * SR)
    if j >= len(buf): return
    n = min(len(stereo), len(buf) - j)
    buf[j:j + n] += stereo[:n].astype(np.float32)


def build_music():
    buf = np.zeros((NS, 2), dtype=np.float32)
    # 8 bars, 2.875 s each = 23.0 s. Warm, understated progression.
    bar = 1.375  # chord every 2.75 s (8 chords + ring-out)
    chords = [
        (45, [57, 60, 64, 67]),      # Am7
        (41, [57, 60, 64, 69]),      # Fmaj7
        (48, [55, 60, 64, 67]),      # Cmaj7
        (43, [55, 59, 62, 64]),      # G6/9-ish
        (45, [57, 60, 64, 67]),
        (41, [57, 60, 65, 69]),      # F6
        (48, [55, 60, 64, 71]),      # Cmaj7
        (43, [55, 59, 62, 67]),      # G
    ]
    starts = [i * 2.75 for i in range(8)]
    for i, ((bass, notes), t0) in enumerate(zip(chords, starts)):
        # soft bass drone
        _, st = tone_stereo(t0, bass, 3.4, 0.036, 0.0, "pad")
        add_event(buf, t0, st)
        for k, m in enumerate(notes):
            _, st = tone_stereo(t0 + 0.03 * k, m, 3.2, 0.014, (-0.3, -0.1, 0.1, 0.3)[k % 4], "pad")
            add_event(buf, t0 + 0.03 * k, st)
        # sparse bell/pluck motif (no distracting high melody)
        for dt, m, v, p in [(0.25, notes[2] + 12, 0.017, 0.25), (1.35, notes[1] + 12, 0.013, -0.25), (2.05, notes[3] + 12, 0.012, 0.35)]:
            if t0 + dt < DUR - 0.3:
                _, st = tone_stereo(t0 + dt, m, 0.9, v, p, "bell")
                add_event(buf, t0 + dt, st)
    # soft pulse/heartbeat on each bar (subtle, adds motion in the "upgrade" story)
    rng = np.random.default_rng(19)
    for i in range(0, int(DUR / 0.6875)):
        tt = 0.1 + i * 0.6875
        if tt > DUR - 0.3: break
        n = int(SR * 0.22)
        x = np.arange(n) / SR
        if i % 2 == 0:
            # soft kick-like thump
            f = 54 + 24 * np.exp(-x * 34)
            phase = 2 * np.pi * np.cumsum(f) / SR
            v = np.sin(phase) * np.exp(-x * 18) * 0.045
        else:
            v = rng.normal(0, 1, n) * np.exp(-x * 85) * 0.014
        v[:96] *= np.linspace(0, 1, 96)
        st = np.stack([v, np.roll(v, 24) * 0.9], 1).astype(np.float32)
        add_event(buf, tt, st)
    return buf


def make_click(kind="click", amp=1.0):
    """Natural-ish mechanical click built from short filtered noise/tone transients."""
    rng = np.random.default_rng(123 if kind == "click" else 456)
    n = int(SR * 0.12)
    t = np.arange(n) / SR
    if kind == "shutter":
        # two-part mechanical shutter: open clack + close clack
        out = np.zeros(n * 2, dtype=np.float32)
        for off, f1, f2, a in [(0.0, 1800, 4200, 1.0), (0.055, 1300, 3100, 0.75)]:
            m = int(SR * 0.09); tt = np.arange(m) / SR
            noise = rng.normal(0, 1, m)
            # crude bandpass via difference of lowpass
            lp = np.convolve(noise, np.ones(5) / 5, "same"); hp = noise - np.convolve(noise, np.ones(38) / 38, "same")
            sig = hp * np.exp(-tt * 75) * (0.6 + 0.4 * np.sin(2 * np.pi * f1 * tt)) + 0.5 * np.sin(2 * np.pi * 190 * tt) * np.exp(-tt * 60)
            sig[:30] *= np.linspace(0, 1, 30)
            k = int(off * SR); out[k:k + m] += sig * a
        out = out / (np.abs(out).max() + 1e-9)
        return out[:n] * amp
    # click: bright tick + low body
    noise = rng.normal(0, 1, n)
    bright = noise - np.convolve(noise, np.ones(12) / 12, "same")
    body = np.sin(2 * np.pi * 360 * t * np.exp(-t * 8)) + 0.5 * np.sin(2 * np.pi * 880 * t) * np.exp(-t * 45)
    sig = bright * np.exp(-t * 140) * 0.8 + body * np.exp(-t * 55) * 0.55
    sig[:40] *= np.linspace(0, 1, 40)
    sig = sig / (np.abs(sig).max() + 1e-9)
    return sig * amp


def whoosh(dur=0.35, f_lo=180, f_hi=900, amp=0.05, seed=1):
    rng = np.random.default_rng(seed)
    n = int(SR * dur); x = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(x / dur, 0, 1)) ** 2.2
    noise = rng.normal(0, 1, n)
    # vary smoothing over time to imply pitch sweep
    a = np.linspace(0.95, 0.55, n)
    sm = np.convolve(noise, np.ones(24) / 24, "same")
    sig = sm * env * amp * 3.0
    return sig.astype(np.float32)


def build_sfx():
    buf = np.zeros((NS, 2), dtype=np.float32)

    def add(m, t, pan=0.0, gain=1.0):
        n = len(m); st = np.zeros((n, 2), dtype=np.float32)
        st[:, 0] = m * (1 - pan) * 0.5 * gain + m * 0.5 * gain
        st[:, 1] = m * (1 + pan) * 0.5 * gain + m * 0.5 * gain
        add_event(buf, t, st)

    # finger taps (paper + keys)
    for i, (tm, amp, pan) in enumerate([(1.04, 0.07, -0.15), (1.42, 0.11, 0.15), (1.98, 0.10, 0.28), (2.52, 0.10, -0.05), (3.04, 0.10, 0.28)]):
        add(make_click("click", amp), tm, pan)
    # lens pop-up: soft servo hum + tiny landing tick
    n = int(SR * 1.12); x = np.arange(n) / SR
    env = np.clip(x / 0.12, 0, 1) * np.clip((1.12 - x) / 0.18, 0, 1)
    f = 92 + 42 * (x / 1.12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = (0.55 * np.sin(ph) + 0.18 * np.sin(2.01 * ph)) * env * 0.036
    rng = np.random.default_rng(22)
    whir = np.convolve(rng.normal(0, 1, n), np.ones(9) / 9, "same") * env * 0.035
    add((hum + whir).astype(np.float32), 3.86, 0.08)
    add(make_click("click", 0.09), 3.88, 0.1)
    add(make_click("click", 0.15), 4.98, 0.1)
    add(whoosh(0.32, amp=0.048, seed=3), 3.78, 0.0)
    # snapped brackets / lens landed soft chime
    for i, (m, v) in enumerate([(66, 0.055), (73, 0.045)]):
        _, st = tone_stereo(4.98 + 0.06 * i, m, 0.8, v, 0.1 * (1 if i else -1), "bell")
        add_event(buf, 4.98 + 0.06 * i, st)
    # pop back to main frame + shutter at 5.6
    add(whoosh(0.25, amp=0.04, seed=4), 5.50, 0.0)
    add(make_click("shutter", 0.19), 5.60, 0.05)
    # chip shot in/out + subtle data tick
    add(whoosh(0.28, amp=0.042, seed=5), 9.68, 0.0)
    add(make_click("click", 0.07), 10.02, -0.2)
    add(make_click("click", 0.055), 10.28, 0.2)
    add(whoosh(0.26, amp=0.038, seed=6), 10.98, 0.0)
    # OCR recognition chime at 11.70
    for i, (m, v, dt) in enumerate([(78, 0.060, 0.0), (81, 0.055, 0.08), (86, 0.05, 0.16)]):
        _, st = tone_stereo(11.70 + dt, m, 0.75, v, (-0.2, 0.0, 0.2)[i], "bell")
        add_event(buf, 11.70 + dt, st)
    # keyboard sliding up / cramped cut at 13.60
    add(whoosh(0.24, amp=0.034, seed=7), 13.56, 0.0)
    add(make_click("click", 0.06), 13.62, 0.0)
    # match cut high-res reveal at 15.40
    add(whoosh(0.42, amp=0.055, seed=8), 15.34, 0.0)
    for i, (m, v, dt) in enumerate([(72, 0.060, 0.0), (76, 0.055, 0.07), (79, 0.050, 0.14), (83, 0.045, 0.21)]):
        _, st = tone_stereo(15.41 + dt, m, 0.95, v, (-0.25, -0.08, 0.08, 0.25)[i], "bell")
        add_event(buf, 15.41 + dt, st)
    # return to main framing at 16.57
    add(whoosh(0.26, amp=0.035, seed=9), 16.50, 0.0)
    # final scan: shutter at 19.44, soft confirm ticks, hint chime at 20.03
    add(whoosh(0.28, amp=0.04, seed=10), 19.34, 0.0)
    add(make_click("shutter", 0.20), 19.44, 0.05)
    add(whoosh(0.42, amp=0.046, seed=11), 19.50, 0.0)
    for i, (m, v, dt) in enumerate([(74, 0.058, 0.0), (78, 0.052, 0.09), (81, 0.052, 0.18), (86, 0.060, 0.27)]):
        _, st = tone_stereo(20.03 + dt, m, 1.0, v, (-0.22, -0.05, 0.1, 0.25)[i], "bell")
        add_event(buf, 20.03 + dt, st)
    # tiny closing tick as page lands (22.92)
    add(make_click("click", 0.06), 22.90, -0.15)
    return buf


def main():
    voice, report = build_vo()
    music = build_music()
    sfx = build_sfx()
    # simple VO ducking of music bed (small, musical)
    env = np.abs(voice)
    win = int(SR * 0.09)
    env = np.convolve(env, np.ones(win) / win, "same")
    duck = 1.0 - np.clip(env / 0.11, 0, 1) * 0.22
    music_d = music * duck[:, None] * 0.92
    sfx_d = sfx
    # master fades: don't duck to zero at start (frame 0 already alive), fade last 0.22 s
    fade_out = np.ones(NS, dtype=np.float32)
    fo = int(SR * 0.25); fade_out[-fo:] = np.linspace(1, 0, fo) ** 1.3
    fi = int(SR * 0.03); fade_out[:fi] = np.linspace(0, 1, fi)
    voice_f = voice * fade_out
    mix = np.stack([voice_f, voice_f], 1) * 1.0 + music_d * fade_out[:, None] + sfx_d * fade_out[:, None]
    # gentle master soft limiter
    mix = np.tanh(mix * 1.06) * 0.96
    save_wav(os.path.join(AUDIO, "vo.wav"), np.stack([voice_f, voice_f], 1))
    save_wav(os.path.join(AUDIO, "music.wav"), (music_d * fade_out[:, None]).astype(np.float32))
    save_wav(os.path.join(AUDIO, "sfx.wav"), (sfx_d * fade_out[:, None]).astype(np.float32))
    save_wav(os.path.join(AUDIO, "mix.wav"), mix)
    # loudness-normalised deliverable (ffmpeg two-pass single pass acceptable)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(AUDIO, "mix.wav"),
                    "-af", "loudnorm=I=-15:TP=-1.5:LRA=7,alimiter=limit=0.94:level=0:latency=1",
                    "-ar", "48000", "-ac", "2", os.path.join(AUDIO, "mix_master.wav")], check=True)
    print("VO segments:")
    for r in report:
        print(" ", r)
    d = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", os.path.join(AUDIO, "mix_master.wav")]).decode().strip()
    print("mix_master duration", d)


if __name__ == "__main__":
    main()

