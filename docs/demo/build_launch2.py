#!/usr/bin/env python3
"""Candor launch film v3 (TED / keynote cut with the owner, buyer and real-life acts), voice-first: two AI narrators (Kokoro TTS, open-weights) drive the edit. Each shot is
stretched to fit what is said over it, title cards hold their last frame, footage is re-timed, and the sound bed
(whooshes, impacts, a tension pulse and a low pad) ducks under the voices.

    python3 docs/demo/build_launch2.py --takes <scratch dir> --out <out dir>      (REUSE=1 REDO=<shot,…> re-renders only those shots)
      <scratch dir> holds cam2/ (camera take), split/, detail/, feat/ (feature clips), titles/ (title cards), w7rec/ (record_wave7.js clips)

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
F = lambda n: J("feat", n + ".webm"); T = lambda n: J("titles", f"t_{n}.mp4"); W7 = lambda n: J("w7rec", n + ".webm")
VOICE = {"A": (A.voice_a, 1.0), "B": (A.voice_b, 1.08)}


def run(args):
    subprocess.run(args, check=True)


def dur_of(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout)


# ------------------------------------------------------------------ the film
# lines: (speaker, text, {at: earliest offset in the shot, gap: pause before}). "|" inside text = a dramatic pause.
L = lambda who, text, **o: (who, text, o)
SHOTS = [
    # ---------------------------------------------------------------- I. the hook
    dict(id="cold", kind="title", src=T("cold"), tr="fade", sfx=[(1.0, "impact")], lines=[L("A", "Every machine.|On the record.", at=0.9)]),
    dict(id="problem", kind="title", src=T("problem"), tr="fadeblack", sfx=[(2.85, "hit")],
         lines=[L("A", "Picture a machine shop in Indore. Forty people, making flanges for Europe.|And one morning, the buyer asks a single question.", at=0.2),
                L("B", "Prove it.", gap=0.35)]),
    dict(id="gap", kind="title", src=T("gap"), tr="hblur", lines=[L("A", "But the proof is scattered.|Machine logs. Electricity bills. Invoices. Spreadsheets.", at=0.2), L("B", "Unsigned.|Unprovable.")]),
    dict(id="meet", kind="title", src=T("meet"), tr="circleopen", glitch=True, sfx=[(0.75, "impact")], lines=[L("A", "So we built Candor.|The factory evidence layer.", at=0.5)]),
    # ---------------------------------------------------------------- II. one shift, on the record
    dict(id="twin", kind="title", src=T("twin"), tr="zoomin", lines=[L("B", "To show you, we built a factory.|Real NASA machine signals. Real steel-plant energy. One full shift.", at=0.3)]),
    dict(id="camA", kind="cam", src=CAM, ss=cm["play"] - 0.6, to=cm["10:35 back to CNC-01"] - 0.2, tr="fadewhite",
         label=("THE FACTORY TWIN · 07:30 → 16:05", "Every reading signed as it happens"),
         lines=[L("A", "Seven-thirty. The shift begins.", at=0.5), L("B", "Every vibration reading, every meter tick, every operator scan is signed the instant it happens, and chained to the one before.", gap=0.4)]),
    dict(id="sp1", kind="cam", src=SPLIT, ss=sm["08:30 B-0248"] + 1.5, to=sm["10:53 alert"] - 4.0, tr="slideleft", glitch=True,
         lines=[L("B", "Real spindle vibration from NASA's milling experiments.|Candor learns each machine's own healthy baseline.", at=0.4)]),
    dict(id="alert", kind="title", src=T("alert"), tr="pixelize", sfx=[(0.25, "impact")], lines=[L("A", "Ten fifty-three.|The machine knew.", at=0.25)]),
    dict(id="sp2", kind="cam", src=SPLIT, ss=sm["10:53 alert"] - 4.0, to=sm["11:24 alert 2"] + 1.0, tr="fadewhite",
         lines=[L("B", "The score crosses its threshold, twice in a row.", at=0.3), L("A", "And the operator… defers the tool change.", gap=0.4)]),
    dict(id="dt2", kind="cam", src=DETAIL, ss=dm["08:31 lot scanned, batch starts"] - 4.5, to=dm["08:58 meter reading"] + 1.5, tr="slideup", glitch=True,
         lines=[L("B", "Every lot scanned. Every meter reading signed. Every part counted.", at=0.4)]),
    dict(id="camC2", kind="cam", src=CAM, ss=cm["14:00 B-0250 starts"] - 0.5, to=cm["END"] - 0.5, tr="dissolve",
         label=("14:00 → 16:05", "Shift ends: 559 good, 41 scrap, all on the record"),
         lines=[L("A", "By four-oh-five: five hundred fifty-nine good parts.|Every one of them, on the record.", at=0.8)]),
    dict(id="insight", kind="title", src=T("insight"), tr="zoomin", sfx=[(0.3, "impact")],
         lines=[L("A", "Now, here's what nobody else can show you.", at=0.2), L("B", "Fifty-seven percent more energy per good part.|Same machine. Deferred maintenance.")]),
    # ---------------------------------------------------------------- III. try to cheat it
    dict(id="f12b", kind="feat", src=F("f12_passport_verify"), ss=8.6, to=13.0, crop=(300, 160, 1000, 562), pan=(0, -20), tr="fadeblack",
         label=("THE BUYER'S BROWSER", "All 35 records re-verified: signatures and chain, no trust in our server"),
         lines=[L("A", "Every batch gets a passport.|And the buyer re-checks every signature in their own browser.", at=0.3)]),
    dict(id="cheat", kind="title", src=T("cheat"), tr="pixelize", sfx=[(-1.6, "riser"), (0.95, "impact")], lines=[L("A", "Now.|Let's cheat.", at=0.2)]),
    dict(id="f14a", kind="feat", src=F("f14_tamper_withheld"), ss=6.2, to=9.8, crop=(170, 338, 1000, 562), pan=(20, 0), tr="fadewhite", glitch=True,
         label=("THE DISHONEST OPERATOR", "Edits B-0250's scrap from 18 to 5, directly in the database"),
         lines=[L("B", "A dishonest operator edits the scrap count, straight in the database.", at=0.3)]),
    dict(id="f14b", kind="feat", src=F("f14_tamper_withheld"), ss=11.0, to=14.6, crop=(300, 0, 1000, 562), pan=(0, 20), tr="fadewhite",
         label=("PASSPORT · B-0250", "Quarantined. The carbon claim is withheld, not rewritten."),
         lines=[L("A", "Candor quarantines the batch, withholds the claim, and names the record that was altered.", at=0.3)]),
    dict(id="caught", kind="title", src=T("caught"), tr="fadewhite", sfx=[(0.2, "hit"), (1.0, "hit"), (1.8, "impact")],
         lines=[L("A", "Caught.", at=0.2), L("A", "Quarantined.", at=1.0, gap=0.05), L("A", "Claim withheld.", at=1.8, gap=0.05),
                L("B", "Seven ways to cheat. Seven automated checks.", gap=0.4)]),
    # ---------------------------------------------------------------- IV. for the owner: the Machine Doctor
    dict(id="owner", kind="title", src=T("owner"), tr="zoomin", glitch=True, sfx=[(0.5, "impact")],
         lines=[L("A", "But catching cheats is only half the story.|What does the owner get?", at=0.3)]),
    dict(id="d1", kind="cam", src=W7("w01_doctor"), ss=0.8, to=10.4, maxspeed=1.6, tr="slideleft",
         label=("MACHINE DOCTOR", "Every component: how worn, and how many working days are left"),
         lines=[L("B", "The Machine Doctor. Every component, how worn it is, and how many working days it has left.", at=0.4),
                L("A", "The cutting insert is past its wear limit. Measured, not guessed.", gap=0.4)]),
    dict(id="d2", kind="cam", src=W7("w01_doctor"), ss=10.6, to=15.1, maxspeed=1.6, tr="slideup",
         label=("FAULT HISTORY · 22 MONTHS", "This spindle bearing fails nearly 3× as often as the cluster's"),
         lines=[L("B", "Twenty-two months of signed faults.|This spindle bearing fails nearly three times as often as the cluster's.", at=0.3)]),
    dict(id="d3", kind="cam", src=W7("w01_doctor"), ss=15.1, to=20.1, maxspeed=1.6, tr="slideup",
         label=("FIX NOW OR RUN TO FAILURE", "Planned in the Sunday window vs a breakdown mid-order"),
         lines=[L("A", "Fix a worn part this Sunday for thousands of rupees.|Or let it break mid-order, and lose lakhs.", at=0.3)]),
    dict(id="d4", kind="cam", src=W7("w01_doctor"), ss=20.1, to=28.6, maxspeed=1.6, tr="slideup",
         label=("FROM THE MARKET", "Equivalent parts for nearly half the price · upgrades that pay back"),
         lines=[L("B", "From the market: equivalent parts for nearly half the price.", at=0.3),
                L("A", "And upgrades that pay for themselves. Auto-standby pays back in about six weeks.", gap=0.3)]),
    dict(id="d5", kind="cam", src=W7("w03_doctor_mini"), ss=2.0, to=17.6, maxspeed=1.6, tr="wipeleft", label_top=True,
         label=("CANDOR MINI", "Our small model, trained by us · answers only from signed records"),
         lines=[L("A", "And you can just ask.", at=0.4),
                L("B", "In English, Hindi or Hinglish. Candor Mini is a small model we trained ourselves, and it answers only from signed records.", gap=0.6)]),
    # ---------------------------------------------------------------- V. for the buyer: the Supplier Room
    dict(id="buyer", kind="title", src=T("buyer"), tr="zoomin", glitch=True, sfx=[(0.5, "impact")], lines=[L("A", "Now the buyer's side.", at=0.6)]),
    dict(id="r1", kind="cam", src=W7("w04_room_top"), ss=1.0, to=8.8, maxspeed=1.4, tr="slideleft",
         label=("SUPPLIER ROOM", "A live credibility score from seven signed parts of the record"),
         lines=[L("B", "The Supplier Room. A live credibility score, built from seven parts of the signed record.|Grade B. Seventy out of a hundred.", at=0.4)]),
    dict(id="r2", kind="cam", src=W7("w05_room_scroll"), ss=2.4, to=6.6, maxspeed=1.6, tr="slideup",
         lines=[L("A", "Every open order, with its real chance of shipping on time.", at=0.3)]),
    dict(id="r3", kind="cam", src=W7("w05_room_scroll"), ss=10.6, to=15.6, maxspeed=1.6, tr="slideup",
         label=("COMMITMENT LEDGER", "Promises from buyer meetings, checked against what happened"),
         lines=[L("B", "Every promise a manager made in a meeting, checked automatically against what really happened.", at=0.3)]),
    dict(id="r4", kind="cam", src=W7("w05_room_scroll"), ss=15.6, to=22.5, maxspeed=1.6, tr="slideup",
         label=("FINANCIAL HEALTH", "Operational proxy, measured vs declared, with a stress test"),
         lines=[L("A", "And the supplier's financial health, with a stress test.|Could they survive a breakdown?", at=0.3)]),
    dict(id="cheatlive", kind="title", src=T("cheatlive"), tr="pixelize", sfx=[(-1.6, "riser"), (1.0, "impact")], lines=[L("A", "Cheat once.|Everyone sees it.", at=0.2)]),
    dict(id="r5", kind="cam", src=W7("w07_room_attack"), ss=2.4, to=15.5, maxspeed=1.4, tr="fadewhite", glitch=True,
         label=("LIVE", "One record edited in the factory database"),
         sfx=[(2.0, "impact")],
         lines=[L("B", "Someone edits one record in the factory's database.", at=0.6),
                L("A", "Seventy… drops to fifty-nine. Live, in front of the buyer.|And the tampered parts stop counting towards the order.", gap=0.6)]),
    dict(id="r6", kind="cam", src=W7("w08_room_whatif"), ss=1.0, to=11.6, maxspeed=1.6, tr="slideleft",
         label=("WHAT IF IT BREAKS?", "Restart cost · order impact · credibility, before it happens"),
         lines=[L("B", "And what if the spindle bearing fails in two days?|The restart cost, the order delay, the hit to credibility. Before it happens.", at=0.3)]),
    # ---------------------------------------------------------------- VI. real life
    dict(id="reallife", kind="title", src=T("reallife"), tr="zoomin", glitch=True, sfx=[(0.5, "impact")],
         lines=[L("A", "In a real factory, there's no animation.", at=0.4), L("B", "Just a phone on every machine.", gap=0.3)]),
    dict(id="c1", kind="cam", src=W7("w10_camera"), ss=2.0, to=20.1, maxspeed=1.6, tr="slideleft",
         label=("CAMERA WITNESS", "Motion, cycles and a signed fingerprint of every frame · demo feed shown"),
         lines=[L("B", "Point any phone at the machine. It measures motion, counts cycles, and signs a fingerprint of every frame.|The key never leaves the phone.", at=0.4)]),
    dict(id="c2", kind="cam", src=W7("w06_room_camera"), ss=1.5, to=13.6, maxspeed=1.6, tr="hblur",
         lines=[L("A", "And the buyer sees it live.|The animated twin, or the real camera.", at=0.4)]),
    dict(id="bothmodes", kind="title", src=T("bothmodes"), tr="wipeleft", lines=[L("B", "Dark for the night shift. Light for the boardroom.", at=0.2)]),
    dict(id="m1", kind="cam", src=W7("w12_room_light"), ss=2.5, to=6.0, maxspeed=1.0, tr="wipeleft", lines=[]),
    dict(id="m2", kind="cam", src=W7("w14_room_dark_static"), ss=2.5, to=6.0, maxspeed=1.0, tr="wipeleft", lines=[]),
    dict(id="m3", kind="cam", src=W7("w13_doctor_light"), ss=2.0, to=5.5, maxspeed=1.0, tr="wipeleft", lines=[]),
    dict(id="m4", kind="cam", src=W7("w15_doctor_dark_static"), ss=2.0, to=5.5, maxspeed=1.0, tr="fadeblack", lines=[]),
    # ---------------------------------------------------------------- VII. everyone
    dict(id="everyone", kind="title", src=T("everyone"), tr="circleopen", sfx=[(0.5, "impact")], lines=[L("A", "So who benefits?", at=0.4)]),
    dict(id="imp", kind="cam", src=W7("w11_impact"), ss=0.8, to=23.0, maxspeed=1.0, zoom=1.04, tr="fadeblack",
         lines=[L("A", "The owner fixes the right part at the right time.", at=2.9), L("B", "Operators get alerts in their own language.", at=5.0, gap=0.1),
                L("A", "The buyer trusts the batch.", at=7.1, gap=0.1), L("B", "Banks lend on evidence.", at=9.2, gap=0.1),
                L("A", "Verifiers sign faster.", at=11.3, gap=0.1), L("B", "Parts makers see real demand.", at=13.4, gap=0.1),
                L("A", "The cluster plans together.", at=15.5, gap=0.1), L("B", "And the planet gets honest carbon numbers.", at=17.6, gap=0.1)]),
    # ---------------------------------------------------------------- VIII. implementable, the ask, the honest part
    dict(id="deploy", kind="title", src=T("deploy"), tr="zoomin", glitch=True, sfx=[(0.5, "impact")],
         lines=[L("A", "And it's implementable today.", at=0.4), L("B", "A five-thousand-rupee phone per machine.|A clamp-on meter per plant.", gap=0.3)]),
    dict(id="cost", kind="title", src=T("cost"), tr="slideleft", sfx=[(0.5, "hit")],
         lines=[L("A", "About forty thousand rupees for a five-machine unit.|Live in about a day.", at=0.5)]),
    dict(id="ask", kind="title", src=T("ask"), tr="fadeblack", sfx=[(0.4, "impact")],
         lines=[L("A", "Here's our ask.|Three lakh rupees, for a ninety-day pilot.", at=0.3),
                L("B", "Three factories. Fifteen machines.|Real batches, real passports, in real buyers' hands.", gap=0.3)]),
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


def caption_filter(seg_id, kicker, title, dur, top=False):
    tw = ImageFont.truetype(FONT, 34).getlength(title); kw = ImageFont.truetype(FONT_B, 19).getlength(kicker) * 1.08
    bw = int(max(tw, kw) + 64); x, y = 64, (60 if top else H - 172)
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
    post = (GLITCH if s.get("glitch") else "") + ",format=yuv420p" + (caption_filter(s["id"], *s["label"], D, s.get("label_top", False)) if s.get("label") else "")
    if s["kind"] == "title":
        nat = s.get("trim") or dur_of(s["src"])
        vf = f"trim=0:{nat:.3f},setpts=PTS-STARTPTS,fps={FPS},tpad=stop_mode=clone:stop_duration={max(0, D - nat) + 0.2:.3f}" + post
        run(["ffmpeg", "-v", "error", "-y", "-i", s["src"], "-vf", vf, *enc]); return out
    src_len = s["to"] - s["ss"]
    sp = max(0.55, src_len / D)                          # re-time the footage to the shot (faster or slower than real time)
    pad = max(0, D - src_len / sp) + 0.2
    base = f"setpts=(PTS-STARTPTS)/{sp:.4f},fps={FPS},tpad=stop_mode=clone:stop_duration={pad:.3f}"
    if s["kind"] == "cam":
        z = s.get("zoom")
        zoom = f",crop=iw/{z}:ih/{z},scale={W}:{H}:flags=lanczos" if z else ""
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['ss']:.3f}", "-t", f"{src_len:.3f}", "-i", s["src"], "-vf", base + zoom + post, *enc])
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
# a soft heartbeat pulse under the tension beats (the alert, the attack, the live cheat)
for a, b in (("alert", "sp2"), ("cheat", "caught"), ("cheatlive", "r5")):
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
final = os.path.join(OUT, "Candor_launch_v3.mp4")
run(["ffmpeg", "-v", "error", "-y", "-i", picture, "-i", mixwav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
     "-ar", "48000", "-ac", "2", "-shortest", final])
json.dump({"total": round(TOTAL, 2), "shots": [{"id": s["id"], "t": round(s["t"], 2), "d": round(s["D"], 2),
           "lines": [{"t": round(p[0], 2), "who": p[2], "text": p[3].replace("|", " ")} for p in s["placed"]]} for s in SHOTS]},
          open(os.path.join(OUT, "timeline.json"), "w"), indent=1)
print(f"TOTAL {TOTAL:.1f}s → {final}")
