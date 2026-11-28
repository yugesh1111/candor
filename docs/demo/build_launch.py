#!/usr/bin/env python3
"""Candor launch film, voice-first: two AI narrators (Kokoro TTS, open-weights) drive the edit. Each shot is
stretched to fit what is said over it, title cards hold their last frame, footage is re-timed, and the sound bed
(whooshes, impacts, a tension pulse and a low pad) ducks under the voices.

    python3 docs/demo/build_launch.py --takes <scratch dir> --out <out dir>
      <scratch dir> holds cam2/ (camera take), split/, detail/, feat/ (feature clips), titles/ (title cards)

Every frame comes from the real app or from titles.html; captions and narration describe only what is on screen.
Kokoro model files: kokoro-v1.0.onnx and voices-v1.0.bin (github.com/thewh1teagle/kokoro-onnx releases) in /opt/kokoro.
"""
import argparse, hashlib, json, math, os, subprocess, wave
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("--takes", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--plan-only", action="store_true")
ap.add_argument("--voice-a", default="af_heart"); ap.add_argument("--voice-b", default="am_fenrir")
A = ap.parse_args()
OUT = A.out; SEG = os.path.join(OUT, "seg"); VO = os.path.join(OUT, "vo"); os.makedirs(SEG, exist_ok=True); os.makedirs(VO, exist_ok=True)
FPS, W, H, SR = 30, 1920, 1080, 48000
FONT = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"; FONT_B = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
J = lambda *p: os.path.join(A.takes, *p)
marks = lambda d: {m[1]: m[0] for m in json.load(open(J(d, "marks.json")))["marks"]}
cm, sm, dm = marks("cam2"), marks("split"), marks("detail")
CAM, SPLIT, DETAIL = J("cam2", "camera_raw.mp4"), J("split", "split_raw.mp4"), J("detail", "detail_raw.mp4")
F = lambda n: J("feat", n + ".webm"); T = lambda n: J("titles", f"t_{n}.mp4")
VOICE = {"A": (A.voice_a, 1.0), "B": (A.voice_b, 1.08)}


def run(args):
    subprocess.run(args, check=True)


def dur_of(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout)


# ------------------------------------------------------------------ the film
# lines: (speaker, text, {at: earliest offset in the shot, gap: pause before}). "|" inside text = a dramatic pause.
L = lambda who, text, **o: (who, text, o)
SHOTS = [
    dict(id="cold", kind="title", src=T("cold"), tr="fade", sfx=[(1.0, "impact")], lines=[L("A", "Every machine.|On the record.", at=0.9)]),
    dict(id="problem", kind="title", src=T("problem"), tr="fadeblack", sfx=[(2.85, "hit")],
         lines=[L("A", "A machine shop in Indore ships to Europe.|And now, the buyer asks one question.", at=0.2), L("B", "Prove it.", gap=0.35)]),
    dict(id="gap", kind="title", src=T("gap"), tr="hblur", lines=[L("A", "The evidence?|Scattered across logs, bills and spreadsheets.", at=0.2), L("B", "Unsigned.|Unprovable.")]),
    dict(id="meet", kind="title", src=T("meet"), tr="circleopen", glitch=True, sfx=[(0.75, "impact")], lines=[L("A", "So we built Candor.|The factory evidence layer.", at=0.5)]),
    dict(id="twin", kind="title", src=T("twin"), tr="zoomin", lines=[L("B", "So we built a factory.|Real NASA machine signals. Real steel-plant energy. One full shift.", at=0.3)]),
    dict(id="camA", kind="cam", src=CAM, ss=cm["play"] - 0.6, to=cm["10:35 back to CNC-01"] - 0.2, speed=1.25, tr="fadewhite",
         label=("THE FACTORY TWIN · 07:30 → 16:05", "CNC-01 runs batch B-0248: every reading signed as it happens"),
         lines=[L("A", "Seven-thirty.|The shift begins.", at=0.5), L("B", "Batch B zero two four eight starts. Every reading, every scan, signed the instant it happens, and chained to the one before.", gap=0.4)]),
    dict(id="sp1", kind="cam", src=SPLIT, ss=sm["08:30 B-0248"] + 1.5, to=sm["10:53 alert"] - 4.0, speed=1.0, tr="slideleft", glitch=True,
         lines=[L("B", "Real spindle vibration from NASA's milling experiments, replayed live.|Candor learns each machine's own healthy baseline.", at=0.4)]),
    dict(id="alert", kind="title", src=T("alert"), tr="pixelize", sfx=[(0.25, "impact")], lines=[L("A", "Ten fifty-three.|The machine knew.", at=0.25)]),
    dict(id="sp2", kind="cam", src=SPLIT, ss=sm["10:53 alert"] - 4.0, to=sm["11:24 alert 2"] + 1.0, speed=0.9, tr="fadewhite",
         lines=[L("B", "The score crosses its threshold, twice in a row.|Abnormal condition.", at=0.3)]),
    dict(id="camB", kind="cam", src=CAM, ss=cm["10:35 back to CNC-01"] + 0.6, to=cm["pull back wide"] + 2.6, speed=1.0, tr="smoothleft",
         label=("10:53 · ABNORMAL CONDITION", "Acknowledged, but the tool change is deferred. B-0249 runs on the worn tool."),
         lines=[L("B", "The operator acknowledges it, and defers the tool change.", at=0.3), L("A", "So batch B zero two four nine runs on a worn tool.", gap=0.4)]),
    dict(id="dt1", kind="cam", src=DETAIL, ss=dm["08:31 lot scanned, batch starts"] - 4.5, to=dm["08:31 lot scanned, batch starts"] + 1.5, speed=1.0, tr="slideup", glitch=True,
         lines=[L("B", "Every material lot, scanned.", at=0.4)]),
    dict(id="dt2", kind="cam", src=DETAIL, ss=dm["08:31 lot scanned, batch starts"] + 2.0, to=dm["08:58 meter reading"] + 1.5, speed=1.0, tr="slideup",
         lines=[L("B", "Every fifteen minutes, the plant meter, signed.", at=0.3)]),
    dict(id="dt3", kind="cam", src=DETAIL, ss=dm["08:58 meter reading"] + 2.0, to=dm["09:40 parts at quality"], speed=1.3, tr="slideup",
         lines=[L("B", "Every part, inspected. Good, or scrap.", at=0.3)]),
    dict(id="camC2", kind="cam", src=CAM, ss=cm["14:00 B-0250 starts"] - 0.5, to=cm["END"] - 0.5, speed=1.45, tr="dissolve",
         label=("14:00 → 16:05", "B-0250 on CNC-02. Shift ends: 559 good, 41 scrap, all on the record"),
         lines=[L("A", "By four-oh-five: five hundred fifty-nine good parts, forty-one scrap.|Every one of them, on the record.", at=1.0)]),
    dict(id="insight", kind="title", src=T("insight"), tr="zoomin", sfx=[(0.3, "impact")],
         lines=[L("A", "Now, here's what nobody else can show you.", at=0.2), L("B", "Fifty-seven percent more energy per good part.|Same machine. Deferred maintenance.")]),
    dict(id="f13", kind="feat", src=F("f13_insight_batches"), ss=1.2, to=7.2, crop=(150, 280, 1000, 562), pan=(30, 0), tr="slideleft",
         label=("THE INSIGHT", "Machine condition, linked to batch energy and emissions evidence"),
         lines=[L("A", "Machine condition, linked to batch energy and emissions evidence.", at=0.3)]),
    dict(id="sign", kind="title", src=T("sign"), tr="wipeleft", trim=4.4, lines=[L("B", "Every event, signed.|Every record, chained.|Merkle-anchored.", at=0.2)]),
    dict(id="f12a", kind="feat", src=F("f12_passport_verify"), ss=1.0, to=4.6, crop=(300, 0, 1000, 562), pan=(0, 30), tr="smoothup",
         label=("BATCH PASSPORT · B-0248", "Every input, factor and signature behind the number"),
         lines=[L("A", "Every batch gets a passport.", at=0.3), L("B", "Inputs, emission factors, provenance.|Where every number comes from.", gap=0.3)]),
    dict(id="f12b", kind="feat", src=F("f12_passport_verify"), ss=8.6, to=13.0, crop=(300, 160, 1000, 562), pan=(0, -20), tr="fadeblack",
         label=("THE BUYER'S BROWSER", "All 35 records re-verified: signatures and chain, no trust in our server"),
         lines=[L("A", "The buyer clicks once, and their own browser re-checks all thirty-five records.|No trust required.", at=0.3)]),
    dict(id="cheat", kind="title", src=T("cheat"), tr="pixelize", sfx=[(-1.6, "riser"), (0.95, "impact")], lines=[L("A", "Now.|Let's cheat.", at=0.2)]),
    dict(id="f14a", kind="feat", src=F("f14_tamper_withheld"), ss=6.2, to=9.8, crop=(170, 338, 1000, 562), pan=(20, 0), tr="fadewhite", glitch=True,
         label=("THE DISHONEST OPERATOR", "Edits B-0250's scrap from 18 to 5, directly in the database"),
         lines=[L("B", "A dishonest operator changes batch B zero two five zero's scrap from eighteen to five, straight in the database.", at=0.3)]),
    dict(id="f14b", kind="feat", src=F("f14_tamper_withheld"), ss=11.0, to=14.6, crop=(300, 0, 1000, 562), pan=(0, 20), tr="hblur",
         label=("PASSPORT · B-0250", "Quarantined. The carbon claim is withheld, not rewritten."),
         lines=[L("A", "Candor quarantines the batch.|The carbon claim is withheld, never rewritten.", at=0.3)]),
    dict(id="f14c", kind="feat", src=F("f14_tamper_withheld"), ss=16.8, to=20.6, crop=(300, 180, 1000, 562), pan=(0, 20), tr="fadewhite",
         label=("THE BUYER'S BROWSER", "Names the altered record: gateway #16, in this batch"),
         lines=[L("B", "And the buyer's browser names the exact record that was altered.", at=0.3)]),
    dict(id="caught", kind="title", src=T("caught"), tr="fadewhite", sfx=[(0.2, "hit"), (1.0, "hit"), (1.8, "impact")],
         lines=[L("A", "Caught.", at=0.2), L("A", "Quarantined.", at=1.0, gap=0.05), L("A", "Claim withheld.", at=1.8, gap=0.05)]),
    dict(id="seven", kind="title", src=T("seven"), tr="squeezeh", sfx=[(0.25, "impact")], lines=[L("B", "Seven ways to fool the record.", at=0.3)]),
    dict(id="dt6", kind="cam", src=DETAIL, ss=dm["attack"] - 0.3, to=dm["energy pinned"] + 3.0, speed=1.0, tr="fadewhite", glitch=True,
         label=("ON THE FLOOR", "Deleted records rejected at ingest · a hand-declared energy figure pinned for review"),
         lines=[L("B", "Delete records on a machine? Rejected at the door.", at=0.4),
                L("A", "Declare energy by hand? Pinned for review, right on the floor.", gap=0.3)]),
    dict(id="f04", kind="feat", src=F("f04_attack_console"), ss=3.0, to=30.0, speed=2.6, crop=(160, 90, 1280, 720), pan=(0, 60), tr="wipeup",
         label=("ATTACK CONSOLE", "Seven manipulations, each flagged by an automated check"),
         lines=[L("B", "Tampered scrap. Replayed readings. Deleted records. Backdated notes. Missing material. A suspicious bill. An expired calibration.", at=0.3),
                ], maxspeed=3.0),
    dict(id="ladder", kind="title", src=T("ladder"), tr="circleopen", sfx=[(1.1, "tick"), (1.9, "tick"), (2.7, "tick"), (3.7, "hit")],
         lines=[L("A", "Three honest statuses.", at=0.2), L("A", "Calculated.", at=1.1, gap=0.1), L("A", "Evidence checked.", at=1.9, gap=0.1), L("A", "Independently verified.", at=2.7, gap=0.1),
                L("B", "Or, quarantined.", at=3.7, gap=0.2)]),
    dict(id="f03", kind="feat", src=F("f03_verifier_signs"), ss=8.4, to=14.8, crop=(300, 0, 1000, 562), pan=(0, 0), tr="radial",
         label=("INDEPENDENT VERIFIER", "Signs the evidence digest. Change the evidence and the signature voids."),
         lines=[L("B", "An independent verifier signs the evidence digest.|Change one byte, and that signature voids itself.", at=0.3)]),
    dict(id="rho", kind="title", src=T("rho"), tr="fadeblack", sfx=[(0.4, "impact")],
         lines=[L("A", "And the machine-health score?", at=0.2), L("B", "A rank correlation of zero point eight nine with measured tool wear, across fourteen NASA test cases.")]),
    dict(id="f15", kind="feat", src=F("f15_evaluation"), ss=1.0, to=7.0, crop=(150, 340, 990, 557), pan=(300, 0), tr="fadeblack",
         label=("EVALUATION", "Scored against measured flank wear in 14 NASA cases. Weak cases shown."),
         lines=[L("A", "A correlation, not an accuracy score.|Weak cases shown. We show our work.", at=0.3)]),
    dict(id="onemore", kind="title", src=T("onemore"), tr="zoomin", lines=[L("A", "Oh.|One more thing.", at=0.3)]),
    dict(id="platform", kind="title", src=T("platform"), tr="slideleft", trim=4.6, sfx=[(0.5, "impact")],
         lines=[L("B", "Candor isn't just a demo.|It's a whole factory, on the record.", at=0.3)]),
    dict(id="o1", kind="feat", src=F("f01_owner_dashboard"), ss=7.6, to=11.0, crop=(160, 0, 1280, 720), pan=(0, 0), tr="slideleft", glitch=True,
         label=("OWNER DASHBOARD", "Health, money lost to idling, and CO₂e per part, for every machine"),
         lines=[L("A", "An owner dashboard: machine health, and the money lost to idling.", at=0.3)]),
    dict(id="o2", kind="feat", src=F("f01_owner_dashboard"), ss=14.4, to=21.6, speed=1.6, crop=(440, 349, 980, 551), pan=(0, 0), tr="slideleft",
         label=("ASK THE MACHINE", "Answers come only from signed records, and every line cites them"),
         lines=[L("B", "Ask the machine anything. Answers come only from signed records.", at=0.3)]),
    dict(id="o4", kind="feat", src=F("f01_owner_dashboard"), ss=49.6, to=53.2, crop=(520, 180, 1040, 585), pan=(0, 0), tr="circleopen", hold=False,
         label=("CARBON & BUYERS", "A zero-knowledge certificate: the claim, without the energy bill"),
         lines=[L("A", "Zero-knowledge certificates prove the carbon claim, without revealing the energy bill.", at=0.3)]),
    dict(id="z1", kind="feat", src=F("f02_zk_certificate"), ss=0.8, to=5.6, crop=(350, 40, 900, 506), pan=(0, 40), tr="slideup",
         label=("ZERO-KNOWLEDGE PROOF", "Groth16 proof checked in the buyer's browser"), lines=[]),
    dict(id="ph2", kind="phone", src=F("f05_phone_sensor"), ss=27.0, to=37.4, speed=1.6, tr="wipeleft",
         lines=[L("B", "Any phone becomes a signed sensor.|It learns a machine's healthy sound in twenty seconds.", at=0.4)]),
    dict(id="cl", kind="feat", src=F("f06_cluster"), ss=4.0, to=7.6, crop=(160, 0, 1280, 720), pan=(0, 30), tr="wipeleft",
         label=("FACTORY CLUSTER", "Benchmark a whole industrial area without sharing anyone's secrets"),
         lines=[L("A", "A cluster benchmark that keeps every factory's secrets.", at=0.3)]),
    dict(id="bk", kind="feat", src=F("f10_bank"), ss=6.8, to=10.4, crop=(160, 0, 1280, 720), pan=(0, 30), tr="fadeblack",
         label=("GREEN-LOAN DESK", "Banks see the factories that chose to share their record"),
         lines=[L("B", "And a green-loan desk, for banks.", at=0.3)]),
    dict(id="deploy", kind="title", src=T("deploy"), tr="zoomin", glitch=True, sfx=[(0.5, "impact")],
         lines=[L("A", "And it's implementable today.", at=0.4),
                L("B", "A five-thousand-rupee phone per machine.|A clamp-on meter and a small Linux box per plant.", gap=0.3)]),
    dict(id="cost", kind="title", src=T("cost"), tr="slideleft", sfx=[(0.5, "hit")],
         lines=[L("A", "A five-machine unit goes on the record for about forty thousand rupees.|Live in about a day.", at=0.5)]),
    dict(id="market", kind="title", src=T("market"), tr="hblur",
         lines=[L("B", "And the timing is now. From 2026, Europe prices carbon at its border.|Evidence gets you the better number.", at=0.3)]),
    dict(id="ask", kind="title", src=T("ask"), tr="fadeblack", sfx=[(0.4, "impact")],
         lines=[L("A", "Here's our ask.|Three lakh rupees, for a ninety-day pilot.", at=0.3),
                L("B", "Three factories. Fifteen machines.|Real installs, and an accredited verifier's review.", gap=0.3),
                L("A", "Real batches. Real passports. In real buyers' hands.", gap=0.4)]),
    dict(id="honest", kind="title", src=T("honest"), tr="fadeblack", sfx=[(1.4, "hit"), (1.9, "hit")],
         lines=[L("A", "And what Candor is not:|not a C-BAM certificate, and not an accredited verifier.", at=0.4), L("B", "A signature proves who said it.|Not that it's true."),
                L("A", "That's why Candor audits.", gap=0.3)]),
    dict(id="end", kind="title", src=T("end"), tr="fade", sfx=[(0.25, "impact")], tail=2.5,
         lines=[L("A", "Candor.", at=0.3), L("AB", "Every machine, on the record.", gap=0.5)]),
]
TDUR = {"fade": .6, "fadeblack": .7, "fadewhite": .35, "hblur": .5, "circleopen": .6, "zoomin": .55, "pixelize": .45, "smoothleft": .5,
        "dissolve": .5, "slideleft": .4, "wipeleft": .4, "vertopen": .5, "smoothup": .5, "squeezeh": .45, "wipeup": .45, "radial": .6, "slideup": .45}

# ------------------------------------------------------------------ voices (Kokoro, cached per line)
from kokoro_onnx import Kokoro
KO = Kokoro("/opt/kokoro/kokoro-v1.0.onnx", "/opt/kokoro/voices-v1.0.bin")
VOICE_FX = ("highpass=f=75,equalizer=f=200:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
            "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,aecho=0.8:0.55:38|74:0.09|0.05,aresample=48000")


def tts(who, text):
    key = hashlib.sha1(f"{who}|{text}|{VOICE.get(who, VOICE['A'])}".encode()).hexdigest()[:12]
    path = os.path.join(VO, key + ".wav")
    if not os.path.exists(path):
        speakers = ["A", "B"] if who == "AB" else [who]
        mixes = []
        for sp in speakers:
            voice, speed = VOICE[sp]; parts = []
            for i, phrase in enumerate(text.split("|")):
                s, sr = KO.create(phrase.strip(), voice=voice, speed=speed, lang="en-us" if voice[0] == "a" else "en-gb")
                s = np.trim_zeros(np.where(np.abs(s) < 1e-4, 0, s)) if len(s) else s
                if i: parts.append(np.zeros(int(0.3 * sr)))
                parts.append(s)
            mixes.append(np.concatenate(parts))
        n = max(len(m) for m in mixes); mix = sum(np.pad(m, (0, n - len(m))) for m in mixes) / len(mixes) ** 0.5
        raw = path + ".raw.wav"; sf.write(raw, mix, 24000)
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", VOICE_FX, "-ac", "1", path]); os.remove(raw)
    a, _ = sf.read(path)
    return a


# ------------------------------------------------------------------ plan: shot durations from the voice
plan, voice_free, t_start = [], 0.0, 0.0
for k, s in enumerate(SHOTS):
    natural = (s.get("trim") or dur_of(s["src"])) if s["kind"] == "title" else (s["to"] - s["ss"]) / s.get("speed", 1.0)
    placed, need = [], 0.0
    for who, text, o in s.get("lines", []):
        audio = tts(who, text); d = len(audio) / SR
        start = max(t_start + o.get("at", 0.3), voice_free + o.get("gap", 0.3))
        placed.append((start, audio, who, text)); voice_free = start + d
        need = max(need, voice_free - t_start)
    hold = s.get("hold", True); spoken = (need + s.get("tail", 0.5)) if hold else 0
    if s["kind"] == "title":
        D = max(min(natural, 3.0), spoken, 1.8)
    else:   # footage speeds up where nothing is said (up to maxspeed), and slows down where a line needs the time
        src_len = s["to"] - s["ss"]; maxsp = s.get("maxspeed", {"cam": 3.0, "feat": 2.0, "phone": 1.8}[s["kind"]])
        D = max(spoken, src_len / maxsp, 2.4)
    s["D"] = D; s["placed"] = placed; s["t"] = t_start; plan.append(s)
    nxt_tr = s.get("tr", "fade"); td = min(TDUR.get(nxt_tr, .5), D / 3)
    s["td"] = td; t_start = t_start + D - td
TOTAL = SHOTS[-1]["t"] + SHOTS[-1]["D"]
print(f"planned total {TOTAL:.1f}s", flush=True)
if A.plan_only:
    for s in SHOTS:
        print(f"{s['id']:<9} {s['t']:7.2f} {s['D']:6.2f}  " + " / ".join(f"{p[2]}:{len(p[1]) / SR:.1f}s" for p in s["placed"]))
    raise SystemExit


# ------------------------------------------------------------------ render shots
def textfile(name, s):
    p = os.path.join(SEG, name + ".txt"); open(p, "w").write(s); return p


def caption_filter(seg_id, kicker, title, dur):
    tw = ImageFont.truetype(FONT, 34).getlength(title); kw = ImageFont.truetype(FONT_B, 19).getlength(kicker) * 1.08
    bw = int(max(tw, kw) + 64); x, y = 64, H - 172
    a = f"if(lt(t,0.35),0,if(lt(t,0.75),(t-0.35)/0.4,if(gt(t,{dur - 0.45:.2f}),max(0,({dur - 0.1:.2f}-t)/0.35),1)))"
    kf, tf = textfile(seg_id + "_k", kicker), textfile(seg_id + "_t", title)
    return (f",drawbox=x={x}:y={y}:w={bw}:h=112:color=0x0b0c0d@0.80:t=fill:enable='between(t,0.45,{dur - 0.3:.2f})'"
            f",drawbox=x={x}:y={y}:w=5:h=112:color=0xe0895a@1:t=fill:enable='between(t,0.45,{dur - 0.3:.2f})'"
            f",drawtext=fontfile={FONT_B}:textfile={kf}:x={x + 32}:y={y + 22}:fontsize=19:fontcolor=0xe0895a:alpha='{a}'"
            f",drawtext=fontfile={FONT}:textfile={tf}:x={x + 32}:y={y + 54}:fontsize=34:fontcolor=0xf3f1eb:alpha='{a}'")


GLITCH = ",rgbashift=rh=-16:bh=16:gv=6:enable='lt(t,0.16)',noise=alls=45:allf=t:enable='lt(t,0.12)',hue=s=0:enable='between(t,0.05,0.09)'"
PH_W, PH_H, PH_X, PH_Y = 452, 978, 330, 51


def phone_assets():
    bg = Image.new("RGB", (W, H), (10, 11, 12))
    g = Image.new("L", (W, H)); ImageDraw.Draw(g).ellipse((PH_X - 500, -200, PH_X + 1000, 1300), fill=60); g = g.filter(ImageFilter.GaussianBlur(220))
    bg = Image.composite(Image.new("RGB", (W, H), (224, 137, 90)), bg, g.point(lambda v: int(v * .55)))
    d = ImageDraw.Draw(bg); tx = 980
    d.text((tx, 300), "PHONE SENSOR", font=ImageFont.truetype(FONT_B, 24), fill=(224, 137, 90))
    for i, line in enumerate(["Any phone becomes", "a signed sensor."]):
        d.text((tx, 350 + i * 84), line, font=ImageFont.truetype(FONT, 72), fill=(243, 241, 235))
    for i, line in enumerate(["It learns the machine's healthy sound in 20 seconds.", "Every reading is signed on the device itself,", "before it ever leaves the shop floor."]):
        d.text((tx, 560 + i * 46), line, font=ImageFont.truetype(FONT, 30), fill=(185, 188, 194))
    bg.save(os.path.join(SEG, "phone_bg.png"))
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fr)
    fd.rounded_rectangle((PH_X - 18, PH_Y - 18, PH_X + PH_W + 18, PH_Y + PH_H + 18), 70, fill=(24, 25, 28, 255), outline=(70, 73, 79, 255), width=3)
    hole = Image.new("L", (W, H), 0); ImageDraw.Draw(hole).rounded_rectangle((PH_X, PH_Y, PH_X + PH_W, PH_Y + PH_H), 52, fill=255)
    a = fr.getchannel("A"); a.paste(0, mask=hole); fr.putalpha(a); fr.save(os.path.join(SEG, "phone_frame.png"))


def render(i, s):
    out = os.path.join(SEG, f"{i:02d}_{s['id']}.mp4"); D = s["D"]
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-an", "-t", f"{D:.3f}", out]
    post = (GLITCH if s.get("glitch") else "") + ",format=yuv420p" + (caption_filter(s["id"], *s["label"], D) if s.get("label") else "")
    if s["kind"] == "title":
        nat = s.get("trim") or dur_of(s["src"])
        vf = f"trim=0:{nat:.3f},setpts=PTS-STARTPTS,fps={FPS},tpad=stop_mode=clone:stop_duration={max(0, D - nat) + 0.2:.3f}" + post
        run(["ffmpeg", "-v", "error", "-y", "-i", s["src"], "-vf", vf, *enc]); return out
    src_len = s["to"] - s["ss"]
    sp = max(0.55, src_len / D)                          # re-time the footage to the shot (faster or slower than real time)
    pad = max(0, D - src_len / sp) + 0.2
    base = f"setpts=(PTS-STARTPTS)/{sp:.4f},fps={FPS},tpad=stop_mode=clone:stop_duration={pad:.3f}"
    if s["kind"] == "cam":
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['ss']:.3f}", "-t", f"{src_len:.3f}", "-i", s["src"], "-vf", base + post, *enc])
    elif s["kind"] == "feat":
        x, y, w, h = s["crop"]; dx, dy = s.get("pan", (0, 0))
        vf = (base + f",crop=1600:900:0:0,scale=3200:1800:flags=lanczos,crop=w={2 * w}:h={2 * h}:x='2*({x}+{dx}*t/{D:.3f})':y='2*({y}+{dy}*t/{D:.3f})'"
              f",scale={W}:{H}:flags=lanczos" + post)
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['ss']:.3f}", "-t", f"{src_len:.3f}", "-i", s["src"], "-vf", vf, *enc])
    elif s["kind"] == "phone":
        fc = f"[1:v]{base},crop=390:844:0:0,scale={PH_W}:{PH_H}:flags=lanczos[ph];[0:v][ph]overlay={PH_X}:{PH_Y}[a];[a][2:v]overlay=0:0{post}[v]"
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", f"{D + 0.3:.3f}", "-i", os.path.join(SEG, "phone_bg.png"),
             "-ss", f"{s['ss']:.3f}", "-t", f"{src_len:.3f}", "-i", s["src"], "-loop", "1", "-t", f"{D + 0.3:.3f}", "-i", os.path.join(SEG, "phone_frame.png"),
             "-filter_complex", fc, "-map", "[v]", *enc])
    return out


phone_assets()
paths = []
REDO = set(os.environ.get("REDO", "").split(","))
for i, s in enumerate(SHOTS):
    cached = os.path.join(SEG, f"{i:02d}_{s['id']}.mp4")
    if os.environ.get("REUSE") and s["id"] not in REDO and os.path.exists(cached) and abs(dur_of(cached) - s["D"]) < 0.08:
        paths.append(cached)
    else:
        paths.append(render(i, s))
    print(f"{i:02d} {s['id']:<9} {s['D']:6.2f}s @ {s['t']:7.2f}", flush=True)

# ------------------------------------------------------------------ assemble picture
inputs, fc = [], []
for k, p in enumerate(paths):
    inputs += ["-i", p]; fc.append(f"[{k}:v]fps={FPS},settb=1/{FPS * 512},setpts=PTS-STARTPTS,format=yuv420p[n{k}]")
last = "[n0]"
for k in range(1, len(SHOTS)):
    prev = SHOTS[k - 1]; off = SHOTS[k]["t"]
    fc.append(f"{last}[n{k}]xfade=transition={prev.get('tr', 'fade')}:duration={prev['td']:.3f}:offset={off:.3f}[x{k}]"); last = f"[x{k}]"
picture = os.path.join(OUT, "picture.mp4")
run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", last, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", "-movflags", "+faststart", picture])

# ------------------------------------------------------------------ sound: voices, bed, ducking
N = int((TOTAL + 1.5) * SR); rng = np.random.default_rng(7)
voice = np.zeros(N); bed = np.zeros(N)


def add(buf, sig, at, gain=1.0):
    s = int(max(0, at) * SR); e = min(N, s + len(sig)); buf[s:e] += sig[: e - s] * gain


def bp(x, f0s, q):
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for n in range(len(x)):
        w0 = 2 * math.pi * f0s[n] / SR; al = math.sin(w0) / (2 * q); c = math.cos(w0)
        yn = (al * x[n] - al * x2 + 2 * c * y1 - (1 - al) * y2) / (1 + al); x2, x1, y2, y1 = x1, x[n], y1, yn; y[n] = yn
    return y


def whoosh(d):
    n = int(d * SR); t = np.linspace(0, 1, n); return bp(rng.standard_normal(n), 250 * (1 + 11 * np.sin(math.pi * t) ** 2), .9) * np.sin(math.pi * t) ** 1.6 * 3


def impact(d=1.6):
    n = int(d * SR); t = np.arange(n) / SR; ph = 2 * math.pi * np.cumsum(38 + 70 * np.exp(-t * 9)) / SR
    return (np.sin(ph) * np.exp(-t * 2.6) + rng.standard_normal(n) * np.exp(-t * 60) * .35) * .9


def hit(d=.5):
    n = int(d * SR); t = np.arange(n) / SR; ph = 2 * math.pi * np.cumsum(70 + 120 * np.exp(-t * 30)) / SR
    return (np.sin(ph) * np.exp(-t * 9) + rng.standard_normal(n) * np.exp(-t * 80) * .5) * .7


def tick(d=.12):
    t = np.arange(int(d * SR)) / SR; return np.sin(2 * math.pi * 1900 * t) * np.exp(-t * 60) * .35


def riser(d=1.6):
    n = int(d * SR); t = np.linspace(0, 1, n); return bp(rng.standard_normal(n), 300 + 3500 * t ** 2, 2.) * t ** 2.2 * 2.4


def glitch_sfx(d=.18):
    n = int(d * SR); t = np.arange(n) / SR; sq = np.sign(np.sin(2 * math.pi * 520 * t)) * (rng.random(n) > .5)
    return (sq * .5 + rng.standard_normal(n) * .5) * np.exp(-t * 18) * .6


SFX = {"impact": (impact, .55), "hit": (hit, .45), "tick": (tick, .5), "riser": (riser, .35)}
for k, s in enumerate(SHOTS):
    for at, kind in s.get("sfx", []):
        fn, g = SFX[kind]; add(bed, fn(), s["t"] + at, g)
    if k and SHOTS[k - 1].get("tr") not in ("fadeblack", "fade", "dissolve"):
        add(bed, whoosh(.75 if SHOTS[k - 1]["tr"] in ("zoomin", "circleopen", "radial") else .55), s["t"] - .25, .22)
    if s.get("glitch"):
        add(bed, glitch_sfx(), s["t"], .5)
    for start, audio, who, text in s["placed"]:
        add(voice, audio, start)
t = np.arange(N) / SR
pad = sum(a * np.sin(2 * math.pi * f * t + p) for f, a, p in ((55, .5, 0), (82.41, .35, 1.3), (110.2, .22, 2.1), (164.8, .08, .4)))
pad *= (.55 + .45 * np.sin(2 * math.pi * t / 11.) ** 2) * np.clip(t / 4, 0, 1) * np.clip((TOTAL - t) / 3, 0, 1)
bed += pad * .05
# a soft heartbeat pulse under the tension beats (the alert, the attack)
for a, b in (("alert", "camB"), ("cheat", "caught")):
    s0 = next(s for s in SHOTS if s["id"] == a)["t"]; s1 = next(s for s in SHOTS if s["id"] == b); s1 = s1["t"] + s1["D"]
    beat = s0
    while beat < s1:
        add(bed, impact(.5) * .5, beat, .35); add(bed, impact(.4) * .35, beat + .28, .3); beat += 0.92
# ducking: the bed drops ~9 dB wherever a voice speaks
env = np.convolve(np.abs(voice), np.ones(int(.05 * SR)) / int(.05 * SR), "same")
duck = np.clip(env / 0.02, 0, 1); duck = np.convolve(duck, np.ones(int(.25 * SR)) / int(.25 * SR), "same")
bed *= 1 - 0.65 * np.clip(duck, 0, 1)
voice /= max(1e-9, np.abs(voice).max()) / .9; bed /= max(1e-9, np.abs(bed).max()) / .55
mix = voice + bed * 0.8
mixwav = os.path.join(OUT, "mix_raw.wav"); sf.write(mixwav, mix / max(1.0, np.abs(mix).max()), SR)
sf.write(os.path.join(OUT, "voice_only.wav"), voice * .9, SR); sf.write(os.path.join(OUT, "bed_only.wav"), bed, SR)
final = os.path.join(OUT, "Candor_launch_AI_voice.mp4")
run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-i", mixwav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
     "-ar", "48000", "-ac", "2", "-shortest", final])
json.dump({"total": round(TOTAL, 2), "shots": [{"id": s["id"], "t": round(s["t"], 2), "d": round(s["D"], 2),
           "lines": [{"t": round(p[0], 2), "who": p[2], "text": p[3].replace("|", " ")} for p in s["placed"]]} for s in SHOTS]},
          open(os.path.join(OUT, "timeline.json"), "w"), indent=1)
print(f"TOTAL {TOTAL:.1f}s → {final}")
