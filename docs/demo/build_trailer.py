#!/usr/bin/env python3
"""Cuts the Candor launch video from the recorded takes: kinetic title cards, the camera take of the full shift,
and the feature clips. Punch-in crops with a slow drift, captions, a phone mock-up, xfade transitions and a
synthesised sound bed (whooshes, impacts and a low pad) that sits under the voice-over.

    python3 docs/demo/build_trailer.py --cam <dir with camera_raw.mp4 + marks.json> --feat <feature clips dir>
                                       --titles <title clips dir> --out <out dir> [--cut full|short]

Every frame comes from the real app; captions describe only what is on screen.
"""
import argparse, json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("--cam", required=True); ap.add_argument("--feat", required=True); ap.add_argument("--titles", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--cut", default="full")
A = ap.parse_args()
OUT = A.out; SEG = os.path.join(OUT, "seg"); os.makedirs(SEG, exist_ok=True)
FPS, W, H = 30, 1920, 1080
FONT = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
marks = {m[1]: m[0] for m in json.load(open(os.path.join(A.cam, "marks.json")))["marks"]}
CAM = os.path.join(A.cam, "camera_raw.mp4")
F = lambda n: os.path.join(A.feat, n + ".webm")
T = lambda n: os.path.join(A.titles, f"t_{n}.mp4")


def run(args):
    subprocess.run(args, check=True)


# ------------------------------------------------------------------ the edit (source, in, out, options)
# kind "title": a title card. kind "cam": the native 1920×1080 camera take. kind "feat": a feature clip whose page
# occupies the top-left 1600×900 of the frame; crop=(x, y, w, h) in that 1600×900 space; pan=(dx, dy) drifts it.
m = marks
EDIT = [
    dict(id="cold", kind="title", src=T("cold"), tr="fade", sfx=[(1.0, "impact"), (1.8, "hit")]),
    dict(id="problem", kind="title", src=T("problem"), tr="fadeblack", sfx=[(2.85, "impact")]),
    dict(id="gap", kind="title", src=T("gap"), tr="hblur", sfx=[]),
    dict(id="meet", kind="title", src=T("meet"), tr="circleopen", sfx=[(0.75, "impact")]),
    dict(id="twin", kind="title", src=T("twin"), tr="zoomin", sfx=[]),
    dict(id="camA", kind="cam", src=CAM, ss=m["play"] - 0.6, to=m["10:35 back to CNC-01"] - 0.2, speed=1.25, tr="fadewhite",
         label=("THE FACTORY TWIN · 07:30 → 16:05", "CNC-01 runs batch B-0248: every reading signed as it happens")),
    dict(id="alert", kind="title", src=T("alert"), tr="pixelize", sfx=[(0.25, "impact")]),
    dict(id="camB", kind="cam", src=CAM, ss=m["10:35 back to CNC-01"] - 0.3, to=m["pull back wide"] + 2.6, speed=1.0, tr="fadewhite",
         label=("10:53 · ABNORMAL CONDITION", "Acknowledged, but the tool change is deferred. B-0249 runs on the worn tool.")),
    dict(id="camC1", kind="cam", src=CAM, ss=m["pull back wide"] + 2.6, to=m["14:00 B-0250 starts"] - 0.5, speed=3.0, tr="smoothleft"),
    dict(id="camC2", kind="cam", src=CAM, ss=m["14:00 B-0250 starts"] - 0.5, to=m["END"] - 0.5, speed=1.45, tr="dissolve",
         label=("14:00 → 16:05", "B-0250 on CNC-02. Shift ends: 559 good, 41 scrap, all on the record")),
    dict(id="insight", kind="title", src=T("insight"), tr="zoomin", sfx=[(0.3, "impact")]),
    dict(id="f13", kind="feat", src=F("f13_insight_batches"), ss=1.2, to=7.2, crop=(150, 280, 1000, 562), pan=(30, 0), tr="slideleft",
         label=("THE INSIGHT", "Machine condition, linked to batch energy and emissions evidence")),
    dict(id="sign", kind="title", src=T("sign"), tr="wipeleft", trim=4.4, sfx=[]),
    dict(id="passport", kind="title", src=T("passport"), tr="vertopen", trim=4.2, sfx=[]),
    dict(id="f12a", kind="feat", src=F("f12_passport_verify"), ss=1.0, to=4.6, crop=(300, 0, 1000, 562), pan=(0, 30), tr="smoothup",
         label=("BATCH PASSPORT · B-0248", "Every input, factor and signature behind the number")),
    dict(id="f12b", kind="feat", src=F("f12_passport_verify"), ss=8.6, to=13.0, crop=(300, 160, 1000, 562), pan=(0, -20), tr="hblur",
         label=("THE BUYER'S BROWSER", "All 35 records re-verified: signatures and chain, no trust in our server")),
    dict(id="cheat", kind="title", src=T("cheat"), tr="fadeblack", sfx=[(-1.6, "riser"), (0.95, "impact")]),
    dict(id="f14a", kind="feat", src=F("f14_tamper_withheld"), ss=6.2, to=9.8, crop=(170, 338, 1000, 562), pan=(20, 0), tr="pixelize",
         label=("THE DISHONEST OPERATOR", "Edits B-0250's scrap from 18 to 5, directly in the database")),
    dict(id="f14b", kind="feat", src=F("f14_tamper_withheld"), ss=11.0, to=14.6, crop=(300, 0, 1000, 562), pan=(0, 20), tr="fadewhite",
         label=("PASSPORT · B-0250", "Quarantined. The carbon claim is withheld, not rewritten.")),
    dict(id="f14c", kind="feat", src=F("f14_tamper_withheld"), ss=16.8, to=20.6, crop=(300, 180, 1000, 562), pan=(0, 20), tr="hblur",
         label=("THE BUYER'S BROWSER", "Names the altered record: gateway #16, in this batch")),
    dict(id="caught", kind="title", src=T("caught"), tr="fadewhite", sfx=[(0.2, "hit"), (1.0, "hit"), (1.8, "impact")]),
    dict(id="seven", kind="title", src=T("seven"), tr="squeezeh", sfx=[(0.25, "impact")]),
    dict(id="f04", kind="feat", src=F("f04_attack_console"), ss=3.0, to=30.0, speed=2.6, crop=(160, 90, 1280, 720), pan=(0, 60), tr="wipeup",
         label=("ATTACK CONSOLE", "Seven manipulations, each flagged by an automated check")),
    dict(id="ladder", kind="title", src=T("ladder"), tr="circleopen", sfx=[(1.1, "tick"), (1.9, "tick"), (2.7, "tick"), (3.7, "hit")]),
    dict(id="f03", kind="feat", src=F("f03_verifier_signs"), ss=8.4, to=14.8, crop=(300, 0, 1000, 562), pan=(0, 0), tr="radial",
         label=("INDEPENDENT VERIFIER", "Signs the evidence digest. Change the evidence and the signature voids.")),
    dict(id="rho", kind="title", src=T("rho"), tr="fadeblack", sfx=[(0.4, "impact")]),
    dict(id="f15", kind="feat", src=F("f15_evaluation"), ss=1.0, to=7.0, crop=(150, 340, 990, 557), pan=(300, 0), tr="smoothleft",
         label=("EVALUATION", "Scored against measured flank wear in 14 NASA cases. Weak cases shown.")),
    dict(id="onemore", kind="title", src=T("onemore"), tr="fadeblack", sfx=[]),
    dict(id="platform", kind="title", src=T("platform"), tr="zoomin", trim=4.6, sfx=[(0.5, "impact")], short=False),
    dict(id="o1", kind="feat", src=F("f01_owner_dashboard"), ss=7.6, to=11.0, crop=(160, 0, 1280, 720), pan=(0, 0), tr="slideleft",
         label=("OWNER DASHBOARD", "Health, money lost to idling, and CO₂e per part, for every machine")),
    dict(id="o2", kind="feat", src=F("f01_owner_dashboard"), ss=14.4, to=21.6, speed=1.6, crop=(440, 349, 980, 551), pan=(0, 0), tr="slideleft",
         label=("ASK THE MACHINE", "Answers come only from signed records, and every line cites them")),
    dict(id="o3", kind="feat", src=F("f01_owner_dashboard"), ss=23.0, to=27.0, crop=(470, 360, 960, 540), pan=(0, 0), tr="slideleft",
         label=("AGENTS", "Agents write the words. A skeptic re-derives every number from the ledger."), short=False),
    dict(id="o4", kind="feat", src=F("f01_owner_dashboard"), ss=49.6, to=53.2, crop=(520, 180, 1040, 585), pan=(0, 0), tr="slideleft",
         label=("CARBON & BUYERS", "A zero-knowledge certificate: the claim, without the energy bill")),
    dict(id="z1", kind="feat", src=F("f02_zk_certificate"), ss=0.8, to=5.6, crop=(350, 40, 900, 506), pan=(0, 40), tr="circleopen",
         label=("ZERO-KNOWLEDGE PROOF", "Groth16 proof checked in the buyer's browser")),
    dict(id="ph1", kind="phone", src=F("f05_phone_sensor"), ss=2.6, to=9.6, speed=1.75, tr="slideup", short=False),
    dict(id="ph2", kind="phone", src=F("f05_phone_sensor"), ss=27.0, to=37.4, speed=1.6, tr="dissolve"),
    dict(id="o5", kind="feat", src=F("f01_owner_dashboard"), ss=58.0, to=60.6, crop=(440, 416, 860, 484), pan=(0, 0), tr="slideleft", cap_top=True,
         label=("INTEGRITY", "The signed ledger, block by block. Red means altered after signing."), short=False),
    dict(id="o6", kind="feat", src=F("f01_owner_dashboard"), ss=61.6, to=64.4, crop=(440, 340, 1000, 562), pan=(0, 0), tr="slideleft",
         label=("DECISIONS", "Agents propose. People decide. Every decision is hash-chained."), short=False),
    dict(id="cl", kind="feat", src=F("f06_cluster"), ss=4.0, to=7.6, crop=(160, 0, 1280, 720), pan=(0, 30), tr="wipeleft",
         label=("FACTORY CLUSTER", "Benchmark a whole industrial area without sharing anyone's secrets"), short=False),
    dict(id="bk", kind="feat", src=F("f10_bank"), ss=6.8, to=10.4, crop=(160, 0, 1280, 720), pan=(0, 30), tr="wipeleft",
         label=("GREEN-LOAN DESK", "Banks see the factories that chose to share their record"), short=False),
    dict(id="mp", kind="feat", src=F("f09_machine_passport"), ss=1.4, to=4.4, crop=(160, 0, 1280, 720), pan=(0, 30), tr="wipeleft",
         label=("MACHINE PASSPORT", "A machine's maintenance history, signed for its next owner"), short=False),
    dict(id="st", kind="feat", src=F("f07_settings"), ss=1.4, to=4.4, crop=(160, 0, 1280, 720), pan=(0, 30), tr="wipeleft",
         label=("ALERTS", "SMS and WhatsApp, in Hindi and English (simulated in this demo)"), short=False),
    dict(id="wa", kind="feat", src=F("f08_watch"), ss=1.4, to=4.2, crop=(160, 0, 1280, 720), pan=(0, 30), tr="wipeleft",
         label=("CANDOR WATCH", "Machine health on the wrist: one buzz, two, or three"), short=False),
    dict(id="tg", kind="feat", src=F("f11_tags"), ss=1.4, to=4.2, crop=(160, 0, 1280, 720), pan=(0, 30), tr="wipeleft",
         label=("MACHINE QR TAGS", "Scan a machine, open its signed record"), short=False),
    dict(id="honest", kind="title", src=T("honest"), tr="fadeblack", sfx=[(1.4, "hit"), (1.9, "hit")]),
    dict(id="end", kind="title", src=T("end"), tr="fadeblack", sfx=[(0.25, "impact")]),
]
if A.cut == "short":
    EDIT = [e for e in EDIT if e.get("short", True)]
TDUR = {"fade": .6, "fadeblack": .7, "fadewhite": .35, "hblur": .5, "circleopen": .6, "zoomin": .55, "pixelize": .45, "smoothleft": .5,
        "dissolve": .5, "slideleft": .4, "wipeleft": .4, "vertopen": .5, "smoothup": .5, "squeezeh": .45, "wipeup": .45, "radial": .6, "slideup": .45}


# ------------------------------------------------------------------ helpers: captions, phone frame
def textfile(name, s):
    p = os.path.join(SEG, name + ".txt"); open(p, "w").write(s); return p


def caption_filter(seg_id, kicker, title, dur, top=False):
    """A lower third that fades in after 0.35 s and out before the cut."""
    tw = ImageFont.truetype(FONT, 34).getlength(title); kw = ImageFont.truetype(FONT_B, 19).getlength(kicker) * 1.08
    bw = int(max(tw, kw) + 64); x, y = 64, (60 if top else H - 172)
    a = f"if(lt(t,0.35),0,if(lt(t,0.75),(t-0.35)/0.4,if(gt(t,{dur - 0.45:.2f}),max(0,({dur - 0.1:.2f}-t)/0.35),1)))"
    kf, tf = textfile(seg_id + "_k", kicker), textfile(seg_id + "_t", title)
    return (f",drawbox=x={x}:y={y}:w={bw}:h=112:color=0x0b0c0d@0.80:t=fill:enable='between(t,0.45,{dur - 0.3:.2f})'"
            f",drawbox=x={x}:y={y}:w=5:h=112:color=0xe0895a@1:t=fill:enable='between(t,0.45,{dur - 0.3:.2f})'"
            f",drawtext=fontfile={FONT_B}:textfile={kf}:x={x + 32}:y={y + 22}:fontsize=19:fontcolor=0xe0895a:alpha='{a}'"
            f",drawtext=fontfile={FONT}:textfile={tf}:x={x + 32}:y={y + 54}:fontsize=34:fontcolor=0xf3f1eb:alpha='{a}'")


PH_W, PH_H, PH_X, PH_Y = 452, 978, 330, 51


def rounded(draw, box, r, fill):
    draw.rounded_rectangle(box, r, fill=fill)


def phone_assets():
    bg = Image.new("RGB", (W, H), (10, 11, 12)); px = bg.load()
    g = Image.new("L", (W, H)); gd = ImageDraw.Draw(g); gd.ellipse((PH_X - 500, -200, PH_X + 1000, 1300), fill=60); g = g.filter(ImageFilter.GaussianBlur(220))
    glow = Image.new("RGB", (W, H), (224, 137, 90)); bg = Image.composite(glow, bg, g.point(lambda v: int(v * .55)))
    d = ImageDraw.Draw(bg)
    tx = 980
    d.text((tx, 300), "PHONE SENSOR", font=ImageFont.truetype(FONT_B, 24), fill=(224, 137, 90))
    serif = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
    for i, line in enumerate(["Any phone becomes", "a signed sensor."]):
        d.text((tx, 350 + i * 84), line, font=ImageFont.truetype(FONT, 72), fill=(243, 241, 235))
    for i, line in enumerate(["It learns the machine's healthy sound in 20 seconds.", "Every reading is signed on the device itself,", "before it ever leaves the shop floor."]):
        d.text((tx, 560 + i * 46), line, font=ImageFont.truetype(FONT, 30), fill=(185, 188, 194))
    bg.save(os.path.join(SEG, "phone_bg.png"))
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fr)
    rounded(fd, (PH_X - 18, PH_Y - 18, PH_X + PH_W + 18, PH_Y + PH_H + 18), 70, (24, 25, 28, 255))
    rounded(fd, (PH_X - 18, PH_Y - 18, PH_X + PH_W + 18, PH_Y + PH_H + 18), 70, None)
    fd.rounded_rectangle((PH_X - 18, PH_Y - 18, PH_X + PH_W + 18, PH_Y + PH_H + 18), 70, outline=(70, 73, 79, 255), width=3)
    hole = Image.new("L", (W, H), 0); ImageDraw.Draw(hole).rounded_rectangle((PH_X, PH_Y, PH_X + PH_W, PH_Y + PH_H), 52, fill=255)
    a = fr.getchannel("A"); a.paste(0, mask=hole); fr.putalpha(a)
    fr.save(os.path.join(SEG, "phone_frame.png"))


# ------------------------------------------------------------------ render each segment to a normalised clip
def render(i, e):
    out = os.path.join(SEG, f"{i:02d}_{e['id']}.mp4")
    sp = e.get("speed", 1.0)
    if e["kind"] == "title":
        dur = e.get("trim") or float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", e["src"]], capture_output=True, text=True).stdout)
        vf = f"fps={FPS},format=yuv420p"
        run(["ffmpeg", "-v", "error", "-y", "-i", e["src"], "-t", f"{dur:.3f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-an", out])
        return out, dur
    dur = (e["to"] - e["ss"]) / sp
    base = f"setpts=(PTS-STARTPTS)/{sp},fps={FPS}"
    if e["kind"] == "cam":
        vf = base + ",format=yuv420p" + (caption_filter(e["id"], *e["label"], dur, e.get("cap_top", False)) if e.get("label") else "")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{e['ss']:.3f}", "-t", f"{e['to'] - e['ss']:.3f}", "-i", e["src"], "-vf", vf,
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-an", out])
    elif e["kind"] == "feat":
        x, y, w, h = e["crop"]; dx, dy = e.get("pan", (0, 0))
        xe = f"2*({x}+{dx}*t/{dur:.3f})"; ye = f"2*({y}+{dy}*t/{dur:.3f})"
        vf = (base + f",crop=1600:900:0:0,scale=3200:1800:flags=lanczos,crop=w={2 * w}:h={2 * h}:x='{xe}':y='{ye}'"
              f",scale={W}:{H}:flags=lanczos,format=yuv420p" + (caption_filter(e["id"], *e["label"], dur, e.get("cap_top", False)) if e.get("label") else ""))
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{e['ss']:.3f}", "-t", f"{e['to'] - e['ss']:.3f}", "-i", e["src"], "-vf", vf,
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-an", out])
    elif e["kind"] == "phone":
        fc = (f"[1:v]{base},crop=390:844:0:0,scale={PH_W}:{PH_H}:flags=lanczos[ph];[0:v][ph]overlay={PH_X}:{PH_Y}[a];[a][2:v]overlay=0:0,format=yuv420p[v]")
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", f"{dur:.3f}", "-i", os.path.join(SEG, "phone_bg.png"),
             "-ss", f"{e['ss']:.3f}", "-t", f"{e['to'] - e['ss']:.3f}", "-i", e["src"], "-loop", "1", "-t", f"{dur:.3f}", "-i", os.path.join(SEG, "phone_frame.png"),
             "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-an", out])
    real = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout)
    return out, real


phone_assets()
clips = []
for i, e in enumerate(EDIT):
    path = os.path.join(SEG, f"{i:02d}_{e['id']}.mp4")
    if os.environ.get("REUSE") and os.path.exists(path):
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout)
    else:
        path, d = render(i, e)
    clips.append((e, path, d)); print(f"{i:02d} {e['id']:<9} {d:6.2f}s", flush=True)

# ------------------------------------------------------------------ assemble with xfade
inputs, fc, timeline = [], [], []
L = clips[0][2]; last = "[n0]"; timeline.append((clips[0][0]["id"], 0.0, clips[0][2]))
for k, c in enumerate(clips):
    inputs += ["-i", c[1]]
    fc.append(f"[{k}:v]fps={FPS},settb=1/{FPS * 512},setpts=PTS-STARTPTS,format=yuv420p[n{k}]")   # one timebase for xfade
for k in range(1, len(clips)):
    e, _, d = clips[k]; tr = clips[k - 1][0].get("tr", "fade"); td = min(TDUR.get(tr, .5), d / 3, clips[k - 1][2] / 3)
    off = L - td
    lab = f"[x{k}]"
    fc.append(f"{last}[n{k}]xfade=transition={tr}:duration={td:.3f}:offset={off:.3f}{lab}")
    timeline.append((e["id"], round(off, 2), round(d, 2), tr)); last = lab; L = L + d - td
total = L
silent = os.path.join(OUT, f"Candor_launch_{A.cut}_silent.mp4")
run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", last, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent])

# ------------------------------------------------------------------ sound bed: whooshes on cuts, impacts on title beats, a low pad
SR = 48000
N = int((total + 1) * SR)
mix = np.zeros(N)
rng = np.random.default_rng(7)


def add(sig, at, gain):
    s = int(max(0, at) * SR); e = min(N, s + len(sig)); mix[s:e] += sig[: e - s] * gain


def biquad_bp(x, f0s, q=1.2):
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for n in range(len(x)):
        w0 = 2 * math.pi * f0s[n] / SR; al = math.sin(w0) / (2 * q); c = math.cos(w0)
        b0, b2, a0, a1, a2 = al, -al, 1 + al, -2 * c, 1 - al
        yn = (b0 * x[n] + b2 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1, y2, y1 = x1, x[n], y1, yn; y[n] = yn
    return y


def whoosh(d=0.7):
    n = int(d * SR); t = np.linspace(0, 1, n); f = 250 * (1 + 11 * np.sin(math.pi * t) ** 2)
    env = np.sin(math.pi * t) ** 1.6
    return biquad_bp(rng.standard_normal(n), f, 0.9) * env * 3.0


def impact(d=1.6):
    n = int(d * SR); t = np.arange(n) / SR; f = 38 + 70 * np.exp(-t * 9); ph = 2 * math.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 2.6); click = rng.standard_normal(n) * np.exp(-t * 60) * 0.35
    return (body + click) * 0.9


def hit(d=0.5):
    n = int(d * SR); t = np.arange(n) / SR; f = 70 + 120 * np.exp(-t * 30); ph = 2 * math.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 9) + rng.standard_normal(n) * np.exp(-t * 80) * 0.5) * 0.7


def tick(d=0.12):
    n = int(d * SR); t = np.arange(n) / SR
    return np.sin(2 * math.pi * 1900 * t) * np.exp(-t * 60) * 0.35


def riser(d=1.6):
    n = int(d * SR); t = np.linspace(0, 1, n); f = 300 + 3500 * t ** 2
    return biquad_bp(rng.standard_normal(n), f, 2.0) * (t ** 2.2) * 2.4


SFX = {"impact": (impact, 0.55), "hit": (hit, 0.45), "tick": (tick, 0.5), "riser": (riser, 0.35)}
starts = {t[0]: t[1] for t in timeline}
for k in range(1, len(timeline)):
    tr = timeline[k][3]; at = timeline[k][1]
    if tr in ("fadeblack", "fade", "dissolve"):
        continue
    add(whoosh(0.75 if tr in ("zoomin", "circleopen", "radial") else 0.55), at - 0.25, 0.22)
for e, _, _ in clips:
    for at, kind in e.get("sfx", []):
        fn, g = SFX[kind]; add(fn(), starts[e["id"]] + at, g)
# low pad: three soft partials with a slow swell, fading in and out
t = np.arange(N) / SR
pad = sum(a * np.sin(2 * math.pi * f * t + p) for f, a, p in ((55, .5, 0), (82.41, .35, 1.3), (110.2, .22, 2.1), (164.8, .08, .4)))
pad *= (0.55 + 0.45 * np.sin(2 * math.pi * t / 11.0) ** 2) * np.clip(t / 4, 0, 1) * np.clip((total - t) / 3, 0, 1)
mix += pad * 0.05
mix /= max(1e-9, np.abs(mix).max()) / 0.7
wav = os.path.join(OUT, f"Candor_launch_{A.cut}_sfx.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
withsfx = os.path.join(OUT, f"Candor_launch_{A.cut}_sfx.mp4")
run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-shortest", withsfx])
json.dump({"total": round(total, 2), "timeline": timeline}, open(os.path.join(OUT, f"timeline_{A.cut}.json"), "w"), indent=1)
print(f"TOTAL {total:.1f}s → {silent}")
for row in timeline:
    print(f"  {row[1]:7.2f}  {row[0]}")
