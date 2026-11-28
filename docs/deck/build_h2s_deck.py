#!/usr/bin/env python3
"""Candor in the official BUILD 2036 Prototype Submission template (Hack2skill).

Opens docs/deck/BUILD2036_template.pptx unchanged (same backgrounds, header band, Poppins headings, slide order) and
fills each slide with Candor's content. The snapshots slide is repeated three times, as the template allows room to
expand. Every screenshot is the running prototype.

    python3 docs/deck/build_h2s_deck.py [out.pptx]          # YOUTUBE_URL=<link> to change the demo-video link
"""
import copy
import os
import sys
import tempfile
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
TPL = ROOT / "docs/deck/BUILD2036_template.pptx"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/Candor_BUILD2036_Hack2skill.pptx"
YT = os.environ.get("YOUTUBE_URL", "https://youtu.be/OQysD1klWu4")
LIVE, GH = "https://candor-build2036.onrender.com", "https://github.com/yugesh1111/candor"
IMG, TMP = ROOT / "docs/img", Path(tempfile.mkdtemp())

INK, GREY, MUTED = RGBColor(0, 0, 0), RGBColor(0x61, 0x61, 0x61), RGBColor(0x8A, 0x8A, 0x8A)
RED, DRED = RGBColor(0xE1, 0x1B, 0x22), RGBColor(0x98, 0x00, 0x00)
SOFT, LINE, PINK, OK = RGBColor(0xF6, 0xF6, 0xF6), RGBColor(0xE0, 0xE0, 0xE0), RGBColor(0xFD, 0xEE, 0xEE), RGBColor(0x1E, 0x7B, 0x3C)
DARK = RGBColor(0x20, 0x27, 0x29)
F, FM, FS = "Poppins", "Poppins Medium", "Poppins SemiBold"


# ------------------------------------------------------------------ helpers
def text(s, x, y, w, h, paras, size=9.5, color=GREY, font=F, align=None, anchor=None, after=None, line=None, bullet=False):
    """paras: str | [para]; para: str | [(text, {size, color, font, link})]."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if anchor:
        tf.vertical_anchor = anchor
    for i, p in enumerate([paras] if isinstance(paras, str) else paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        for r in ([p] if isinstance(p, (str, tuple)) else p):
            t, o = (r, {}) if isinstance(r, str) else r
            run = para.add_run()
            run.text = t
            fo = run.font
            fo.name, fo.size, fo.color.rgb = o.get("font", font), Pt(o.get("size", size)), o.get("color", color)
            if o.get("link"):
                run.hyperlink.address = o["link"]
                fo.color.rgb = o.get("color", RED)
        if align is not None:
            para.alignment = align
        if after is not None:
            para.space_after = Pt(after)
        if line:
            para.line_spacing = line
        if bullet:
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.15)))
            pPr.set("indent", str(-Inches(0.15)))
            c = etree.SubElement(etree.SubElement(pPr, qn("a:buClr")), qn("a:srgbClr"))
            c.set("val", "980000")
            etree.SubElement(pPr, qn("a:buSzPct")).set("val", "80000")
            etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Arial")
            etree.SubElement(pPr, qn("a:buChar")).set("char", "●")
    return tb


def box(s, x, y, w, h, fill=SOFT, line=LINE, lw=0.75, r=0.08):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = min(0.5, r / min(w, h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    return nostyle(sh)


def nostyle(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None:
        sh._element.remove(st)
    return sh


def bar(s, x, y, w, h, color=RED):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    return nostyle(sh)


def dot(s, x, y, d=0.09, color=RED):
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    nostyle(sh)


def prep(name, maxw=1700, crop=None):
    im = Image.open(IMG / name).convert("RGB")
    if crop:
        im = im.crop(crop)
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    out = TMP / f"{Path(name).stem}_{abs(hash(crop)) % 10**6}.jpg"
    im.save(out, quality=86, optimize=True)
    return out, im.width / im.height


def pic(s, name, x, y, w=None, h=None, border=True, crop=None, maxw=1700, align="c"):
    """Place an image; with both w and h it is fitted inside the box (centred, or left-aligned with align='l')."""
    path, ar = prep(name, maxw, crop)
    if w and h:
        nw, nh = (h * ar, h) if w / h > ar else (w, w / ar)
        x, y = x + ((w - nw) / 2 if align == "c" else 0), y + (h - nh) / 2
        w, h = nw, nh
    elif w:
        h = w / ar
    else:
        w = h * ar
    p = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    if border:
        p.line.color.rgb = LINE
        p.line.width = Pt(0.75)
    return x, y, w, h


def arrow(s, x1, y1, x2, y2, color=DRED, w=1.25):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(w)
    te = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
    te.set("type", "triangle"), te.set("w", "med"), te.set("len", "med")
    nostyle(c)


def heading(s, title, sub=None):
    """Re-use the template's own heading box (Poppins Medium 16 pt, black) and put a one-line takeaway under it."""
    tb = next(sh for sh in s.shapes if sh.has_text_frame)
    tf = tb.text_frame
    p0 = tf.paragraphs[0]
    p0.runs[0].text = title
    for r in p0.runs[1:]:
        p0._p.remove(r._r)
    for p in tf.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    pPr = p0._p.get_or_add_pPr()
    for tag in ("a:spcBef",):
        for e in pPr.findall(qn(tag)):
            pPr.remove(e)
    tb.left, tb.top, tb.width, tb.height = Inches(0.3), Inches(0.66), Inches(9.4), Inches(0.46)
    if sub:
        text(s, 0.4, 1.08, 9.2, 0.25, sub, size=10, color=GREY)


def card(s, x, y, w, h, title, body, n=None, fill=SOFT, line=LINE, tsize=9.5, bsize=8, tcolor=INK):
    box(s, x, y, w, h, fill, line)
    tx = x + 0.12
    if n is not None:
        text(s, x + 0.1, y + 0.08, 0.3, 0.2, f"{n:02d}", size=8, color=RED, font=FS)
        tx = x + 0.4
    text(s, tx, y + 0.07, w - (tx - x) - 0.1, 0.22, title, size=tsize, color=tcolor, font=FS)
    text(s, x + 0.12, y + 0.07 + tsize / 72 * 1.55, w - 0.24, h - 0.3, body, size=bsize, color=GREY, line=1.05)


def caption(s, x, y, w, t, size=7.5, align=PP_ALIGN.LEFT):
    text(s, x, y, w, 0.2, t, size=size, color=MUTED, align=align)


def duplicate(prs, src):
    """Copy a slide (background picture and heading box) to the end of the deck."""
    new = prs.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    rmap = {}
    for rid, rel in src.part.rels.items():
        if "image" in rel.reltype:
            rmap[rid] = new.part.relate_to(rel.target_part, rel.reltype)
    for sh in src.shapes:
        el = copy.deepcopy(sh._element)
        for blip in el.iter(qn("a:blip")):
            blip.set(qn("r:embed"), rmap[blip.get(qn("r:embed"))])
        new.shapes._spTree.append(el)
    return new


def move(prs, slide, index):
    lst = prs.slides._sldIdLst
    el = next(e for e in lst if prs.part.related_part(e.get(qn("r:id"))) is slide.part)
    lst.remove(el)
    lst.insert(index, el)


# ------------------------------------------------------------------ build
prs = Presentation(TPL)
S = list(prs.slides)
snap2, snap3 = duplicate(prs, S[9]), duplicate(prs, S[9])
move(prs, snap2, 10)
move(prs, snap3, 11)

# 1 — team & problem statement ---------------------------------------------------------------------------------------
s = S[0]
vals = {"Team Name": "Candor", "Team Leader Name": "Amritha S", "Problem Statement": "Manufacturing Renaissance: factory-floor proof for global buyers"}
for sh in s.shapes:
    if sh.has_text_frame:
        key = sh.text_frame.text.split(":")[0].strip()
        if key in vals:
            p = sh.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = " " + vals[key]
            r.font.name, r.font.size = F, Pt(13 if key == "Problem Statement" else 15)
            r.font.color.rgb = RED if key == "Team Name" else GREY
text(s, 6.55, 3.72, 3.1, 0.95, [
    [("▶  Demo video", {"link": YT, "font": FS, "size": 10})],
    [("●  Live prototype (no sign-in)", {"link": LIVE, "font": FS, "size": 10})],
    [("●  GitHub: yugesh1111/candor", {"link": GH, "font": FS, "size": 10})]], after=4, align=PP_ALIGN.RIGHT)

# 2 — brief ----------------------------------------------------------------------------------------------------------
s = S[1]
heading(s, "Brief about the Prototype:", "Candor is a factory evidence layer: signed where it happens, judged from the record, checked by the buyer.")
text(s, 0.4, 1.45, 5.0, 1.15,
     "A ₹5,000 phone on each machine, a clamp-on meter per plant and the operator's scans sign every reading, camera frame "
     "and even the promises made in buyer meetings, and chain each record to the one before. From that signed record "
     "Candor works out what each side needs, and cites the records behind every number.", size=9.5, line=1.1)
text(s, 0.4, 2.62, 5.0, 2.7, [
    [("For the buyer: Supplier Room. ", {"font": FS, "color": INK}), "A live credibility score from seven signed parts, verified order progress, "
     "promises from meetings checked against what happened, financial health with a stress test, and batch passports they verify themselves."],
    [("For the owner: Machine Doctor. ", {"font": FS, "color": INK}), "Which part wears out next, its fault history against the cluster, "
     "fix-now vs breakdown cost, cheaper market parts and upgrades that pay back."],
    [("For everyone: Candor Mini. ", {"font": FS, "color": INK}), "A 77,843-parameter model we trained ourselves. Ask in English, Hindi or "
     "Hinglish; it answers only from signed records and refuses to guess."],
    [("Cheat once, everyone sees it. ", {"font": FS, "color": RED}), "Edit one record in the database and the auditor quarantines the batch; "
     "the buyer's score drops from 70 to 59, live."]], size=9, bullet=True, after=5, line=1.05)
pic(s, "w7-room.png", 5.65, 1.45, w=3.95)
caption(s, 5.65, 3.95, 3.95, "Supplier Room (buyer): live credibility, orders, camera or animated twin")
pic(s, "w7-doctor.png", 5.65, 4.2, w=1.75)
pic(s, "w7-camera.png", 7.8, 4.2, w=1.75)
caption(s, 5.65, 5.31, 1.75, "Machine Doctor (owner)", size=7)
caption(s, 7.8, 5.31, 1.75, "Camera witness (real life)", size=7)

# 3 — opportunity ----------------------------------------------------------------------------------------------------
s = S[2]
heading(s, "Opportunity", "Nothing today ties a machine reading to a batch, a promise or a rupee. Candor does, and the buyer can check it.")
cols = [("How different is it from any of the other existing ideas?", [
            "Condition-monitoring tools watch machines; carbon calculators work from monthly bills. Neither is evidence a buyer can check.",
            "Candor signs each event where it happens and builds every judgement (credibility, finance, wear, cost) from that record.",
            "The buyer verifies in their own browser instead of trusting the supplier's server or a PDF."]),
        ("How will it be able to solve the problem?", [
            "A phone per machine (sensor and camera witness) and a clamp-on meter per plant capture the whole shift.",
            "The ledger chains every record; 10 audit checks hunt for edits, replays, gaps and backdating, and quarantine failures.",
            "Owners get the Machine Doctor, buyers get the Supplier Room and passports, and anyone can ask Candor Mini."]),
        ("USP of the proposed solution", [
            "Every number cites the signed records behind it, and measured figures are told apart from declared ones.",
            "Seven live attacks, each caught by a named check with an automated test.",
            "Our own small language model, trained by us: offline, 204 KB, English, Hindi and Hinglish, and it refuses to guess.",
            "About ₹40,000 for a five-machine unit, live in a day."])]
for i, (h, items) in enumerate(cols):
    x = 0.4 + i * 3.1
    box(s, x, 1.45, 2.95, 3.9)
    bar(s, x, 1.45, 2.95, 0.05)
    text(s, x + 0.17, 1.62, 2.65, 0.5, h, size=10.5, color=INK, font=FS, line=1.0)
    text(s, x + 0.17, 2.2, 2.65, 3.05, items, size=9, bullet=True, after=6, line=1.08)

# 4 — features -------------------------------------------------------------------------------------------------------
s = S[3]
heading(s, "List of features offered by the solution", "15 new features on the signed record, all working in the live prototype.")
groups = [("FOR THE BUYER · SUPPLIER ROOM", [
              ("Live credibility score", "Seven signed parts, graded A–E; drops live on tampering"),
              ("Commitment ledger", "Promises from buyer meetings, auto-checked; each manager's record"),
              ("Verified order progress", "Only verified production counts; on-time chance per order"),
              ("Financial health", "Operational proxy; measured vs declared; breakdown stress test"),
              ("What-if simulator", "A part fails in N days: restart cost, order delay, credibility")]),
          ("FOR THE OWNER · MACHINE DOCTOR", [
              ("Wear map", "7 components per machine; measured tool wear (NASA)"),
              ("Fault history & proneness", "22 signed months; each failure rate vs the cluster median"),
              ("Restart & repair cost", "Fix in the Sunday window vs run to failure, in ₹"),
              ("Market replacements", "OEM, equivalent or rebuilt: price, lead time, life; best value"),
              ("Upgrades that pay back", "From metered energy; payback months; honest 'not needed'")]),
          ("REAL LIFE, AI & EVERYONE", [
              ("Camera witness", "Any phone camera: motion, cycles, a signed hash of each frame"),
              ("Live floor view", "Buyer switches between the real camera and the animated twin"),
              ("Candor Mini", "Our 77,843-parameter model; EN / HI / Hinglish; cites records"),
              ("Cluster comparison", "Your score against anonymised peers, part by part"),
              ("Who-benefits map", "8 stakeholders, each benefit traced to signed evidence")])]
n = 1
for g, (gt, items) in enumerate(groups):
    x = 0.4 + g * 3.1
    text(s, x, 1.42, 2.95, 0.2, gt, size=8, color=RED, font=FS)
    for k, (t, d) in enumerate(items):
        card(s, x, 1.66 + k * 0.6, 2.95, 0.53, t, d, n=n, tsize=9, bsize=7.5)
        n += 1
text(s, 0.4, 4.69, 9.2, 0.62, [
    [("Built on the evidence core: ", {"font": FS, "color": INK, "size": 8}),
     ("Factory Twin on real NASA & UCI data · Ed25519-signed, hash-chained ledger with Merkle anchoring · abnormal-condition score · "
      "batch energy & CO₂e · adversarial auditor (10 checks) · 7-attack console · buyer passport verified in-browser · independent verifier · "
      "zero-knowledge carbon certificate · phone sensor · cluster & bank views · light and dark themes", {"size": 8})]], line=1.1)

# 5 — process flow & use cases ---------------------------------------------------------------------------------------
s = S[4]
heading(s, "Process flow diagram & use cases", "From a machine reading to a buyer's decision, in eight steps. A failed check stops the claim.")
steps = [("1  Capture", "Phone sensor & camera, plant meter, operator scans, meeting notes"),
         ("2  Sign", "Ed25519 on the device, before data leaves the floor"),
         ("3  Chain", "Signature, sequence and link checked; the day is Merkle-anchored"),
         ("4  Analyse", "Baselines, wear, batch energy & CO₂e, order progress"),
         ("5  Audit", "10 adversarial checks; a failure quarantines the batch"),
         ("6  Judge", "Credibility, commitments, finance, restart cost, what-if"),
         ("7  Share", "Supplier Room & passports, verified in the buyer's browser"),
         ("8  Act", "Owner fixes the right part, verifier signs, bank lends")]
BW, BH, GAP, X0 = 2.05, 0.92, 0.33, 0.42
for i, (t, d) in enumerate(steps):
    row = i // 4
    col = i % 4 if row == 0 else 3 - i % 4
    x, y = X0 + col * (BW + GAP), 1.45 + row * 1.3
    hot = i == 4
    box(s, x, y, BW, BH, PINK if hot else SOFT, RED if hot else LINE, lw=1 if hot else 0.75)
    text(s, x + 0.13, y + 0.1, BW - 0.2, 0.25, t, size=10.5, color=RED if hot else INK, font=FS)
    text(s, x + 0.13, y + 0.38, BW - 0.24, 0.52, d, size=8, line=1.05)
    if row == 0 and col < 3:
        arrow(s, x + BW + 0.03, y + BH / 2, x + BW + GAP - 0.03, y + BH / 2)
    if i == 3:
        arrow(s, x + BW / 2, y + BH + 0.03, x + BW / 2, y + 1.3 - 0.03)
    if row == 1 and col > 0:
        arrow(s, x - 0.03, y + BH / 2, x - GAP + 0.03, y + BH / 2)
text(s, 0.42, 4.0, 9.2, 0.2, "USE CASES", size=8, color=RED, font=FS)
actors = [("Factory owner", "Sees which part fails next and what a breakdown would cost; buys the cheaper equivalent part"),
          ("Operator / fitter", "Gets the alert on the machine, in Hindi; every action is signed to their name"),
          ("EU buyer", "Watches the Supplier Room, asks Candor Mini, verifies each batch passport"),
          ("Verifier", "Signs an evidence digest; the signature voids if the evidence changes"),
          ("Bank & cluster", "Lends and benchmarks on scores and aggregates, never raw data")]
for i, (t, d) in enumerate(actors):
    x = 0.42 + i * 1.86
    card(s, x, 4.22, 1.76, 1.12, t, d, tsize=9, bsize=7.5)

# 6 — wireframes / screens -------------------------------------------------------------------------------------------
s = S[5]
heading(s, "Wireframes/Mock diagrams of the proposed solution", "Screens of the working prototype, light mode (every page also has a dark theme).")
screens = [("w7-room.png", "Supplier Room: the buyer's live view"), ("w7-doctor.png", "Machine Doctor: the owner's view"),
           ("w7-camera.png", "Camera witness: a phone signs what it sees"), ("floor-wide.jpg", "Factory Twin: one shift on real data"),
           ("w7-mini.png", "Candor Mini: ask in plain language"), ("w7-impact.png", "Who benefits: 8 stakeholders")]
for i, (f, c) in enumerate(screens):
    x, y = 0.4 + (i % 3) * 3.1, 1.45 + (i // 3) * 1.97
    bx, by, bw, bh = pic(s, f, x, y, 2.95, 1.66)
    caption(s, x, y + 1.7, 2.95, c, size=8, align=PP_ALIGN.CENTER)

# 7 — architecture ---------------------------------------------------------------------------------------------------
s = S[6]
heading(s, "Architecture diagram of the proposed solution", "Devices sign, the server chains, audits and judges, and each audience sees only what it needs.")
box(s, 0.4, 1.45, 2.3, 3.9, SOFT, LINE)
text(s, 0.55, 1.55, 2.0, 0.2, "ON THE FACTORY FLOOR", size=8, color=RED, font=FS)
for i, t in enumerate(["Phone sensor (PWA): mic + motion; key stays on the device", "Camera witness: frame hash + thumbnail, signed every 5 s",
                       "Clamp-on plant meter + Linux edge box", "Operator terminal: lot, batch, QC scans; meeting notes",
                       "Twin replay: NASA Milling + UCI steel-plant data"]):
    box(s, 0.52, 1.83 + i * 0.69, 2.06, 0.6, RGBColor(0xFF, 0xFF, 0xFF), LINE)
    text(s, 0.62, 1.88 + i * 0.69, 1.88, 0.52, t, size=7.5, color=DARK, anchor=MSO_ANCHOR.MIDDLE, line=1.0)
box(s, 3.0, 1.45, 4.0, 3.9, DARK, DARK)
text(s, 3.15, 1.55, 3.7, 0.2, "CANDOR SERVER · FastAPI · Docker on Render", size=8, color=RGBColor(0xFF, 0x8A, 0x80), font=FS)
mods = [("Ingest", "signature, sequence, chain link"), ("Ledger", "SQLite (WAL), Merkle anchors, OpenTimestamps"),
        ("Analytics", "baselines, wear, batch energy & CO₂e"), ("Auditor", "10 adversarial checks, quarantine"),
        ("Trust engines", "credibility, commitments, finance, orders, what-if"), ("Machine Doctor", "wear, proneness, restart cost, market, upgrades"),
        ("Candor Mini", "our 77,843-param model, answers cite records"), ("Proofs & agents", "Groth16 ZK, W3C VC; skeptic re-derives numbers")]
for i, (t, d) in enumerate(mods):
    x, y = 3.12 + (i % 2) * 1.9, 1.83 + (i // 2) * 0.86
    box(s, x, y, 1.8, 0.76, RGBColor(0x2C, 0x34, 0x37), RGBColor(0x3A, 0x43, 0x46))
    text(s, x + 0.1, y + 0.07, 1.6, 0.2, t, size=8.5, color=RGBColor(0xFF, 0xFF, 0xFF), font=FS)
    text(s, x + 0.1, y + 0.3, 1.62, 0.45, d, size=7, color=RGBColor(0xC9, 0xCD, 0xCF), line=1.0)
box(s, 7.3, 1.45, 2.3, 3.9, SOFT, LINE)
text(s, 7.45, 1.55, 2.0, 0.2, "WHO SEES WHAT", size=8, color=RED, font=FS)
for i, t in enumerate(["Owner: Machine Doctor, alerts, dashboard", "Buyer: Supplier Room, passports, verified in-browser (WebCrypto)",
                       "Operator: alerts on phone & watch, in Hindi", "Verifier: signs the evidence digest",
                       "Bank & cluster: scores and aggregates only"]):
    box(s, 7.42, 1.83 + i * 0.69, 2.06, 0.6, RGBColor(0xFF, 0xFF, 0xFF), LINE)
    text(s, 7.52, 1.88 + i * 0.69, 1.88, 0.52, t, size=7.5, color=DARK, anchor=MSO_ANCHOR.MIDDLE, line=1.0)
arrow(s, 2.72, 3.4, 2.98, 3.4)
arrow(s, 7.02, 3.4, 7.28, 3.4)

# 8 — technologies ---------------------------------------------------------------------------------------------------
s = S[7]
heading(s, "Technologies to be used in the solution:", "Open source end to end; runs on a ₹5,000 phone and a small cloud VM.")
rows = [("Backend", "Python 3 · FastAPI · Uvicorn · SQLite (WAL) · Docker on Render"),
        ("Integrity", "Ed25519 signatures · SHA-256 hash chains · Merkle trees · OpenTimestamps · W3C Verifiable Credentials"),
        ("Zero knowledge", "circom · snarkjs · Groth16 on BN254 (carbon bound, uptime)"),
        ("Trust engines", "NumPy · per-machine baselines · MTBF from signed faults · restart cost · order risk · finance stress test"),
        ("Candor Mini", "Hashed n-gram features + softmax classifier trained by us in NumPy (77,843 params, 204 KB) · slot extraction"),
        ("Data", "NASA Milling (vibration, current, flank wear) · UCI Steel Industry Energy · signed synthetic 22-month history"),
        ("Frontend", "Vanilla JS modules · SVG & Canvas · WebCrypto · getUserMedia camera · installable PWA · light & dark themes"),
        ("Agents", "Deterministic rule engine, optional Gemini rewording, a skeptic that re-derives every number"),
        ("Quality", "pytest (42 tests) · Playwright end-to-end journey (96 checks) · smoke test · one test per attack")]
for i, (k, v) in enumerate(rows):
    y = 1.45 + i * 0.43
    box(s, 0.4, y, 9.2, 0.37, SOFT if i % 2 == 0 else RGBColor(0xFF, 0xFF, 0xFF), LINE)
    text(s, 0.55, y + 0.09, 1.6, 0.22, k, size=9, color=RED, font=FS)
    text(s, 2.1, y + 0.09, 7.4, 0.22, v, size=8.5, color=DARK)

# 9 — cost -----------------------------------------------------------------------------------------------------------
s = S[8]
heading(s, "Estimated implementation cost:", "About ₹40,000 to put a five-machine unit on the record; ₹3 lakh for a 90-day, three-factory pilot.")
box(s, 0.4, 1.45, 4.45, 3.9)
text(s, 0.6, 1.6, 4.0, 0.2, "ONE FIVE-MACHINE UNIT", size=8, color=RED, font=FS)
for i, (k, v) in enumerate([("5 Android phones (sensor + camera)", "₹25,000"), ("Clamp-on meter + Linux edge box", "₹15,000"),
                            ("Candor server (open source)", "₹0"), ("Cloud VM and anchoring", "≈ ₹1,500 / month"), ("Setup time", "about a day")]):
    y = 1.95 + i * 0.42
    text(s, 0.6, y, 2.9, 0.3, k, size=9.5, color=DARK)
    text(s, 3.3, y, 1.35, 0.3, v, size=9.5, color=INK, font=FS, align=PP_ALIGN.RIGHT)
bar(s, 0.6, 4.08, 4.05, 0.012, LINE)
text(s, 0.6, 4.2, 4.05, 0.45, "≈ ₹40,000 one-time", size=22, color=RED, font=FS)
text(s, 0.6, 4.78, 4.05, 0.4, "Indian retail prices. Business model: a per-machine subscription; buyers, verifiers and banks read passports and scores.", size=8, color=MUTED, line=1.05)
box(s, 5.1, 1.45, 4.5, 3.9, DARK, DARK)
text(s, 5.3, 1.6, 4.1, 0.2, "OUR ASK: ₹3 LAKH FOR A 90-DAY PILOT", size=8, color=RGBColor(0xFF, 0x8A, 0x80), font=FS)
text(s, 5.3, 1.9, 4.1, 0.3, "3 factories · 15 machines · Indore–Pithampur", size=12, color=RGBColor(0xFF, 0xFF, 0xFF), font=FM)
for i, (k, v) in enumerate([("Hardware for 15 machines", 1.2), ("Field installs & support", 1.0), ("Accredited-verifier method review", 0.6), ("Cloud, anchoring, domain", 0.2)]):
    y = 2.45 + i * 0.45
    text(s, 5.3, y, 2.25, 0.3, k, size=9, color=RGBColor(0xE6, 0xE8, 0xE9))
    bx = 7.55
    box(s, bx, y + 0.07, 1.25, 0.13, RGBColor(0x3A, 0x43, 0x46), None, r=0.06)
    box(s, bx, y + 0.07, max(0.08, 1.25 * v / 1.2), 0.13, RGBColor(0xFF, 0x5A, 0x50), None, r=0.06)
    text(s, 8.85, y, 0.6, 0.3, f"₹{v:.1f} L", size=9, color=RGBColor(0xFF, 0xFF, 0xFF), font=FS, align=PP_ALIGN.RIGHT)
text(s, 5.3, 4.35, 4.1, 0.9, "Outcome: real batches and passports in real buyers' hands, energy per good part measured before and after, "
     "and the credibility and Machine Doctor numbers re-measured on real plant data.", size=8.5, color=RGBColor(0xC9, 0xCD, 0xCF), line=1.08)

# 10 — snapshots (three slides) --------------------------------------------------------------------------------------
s = S[9]
heading(s, "Snapshots of the prototype (1/3): the buyer's Supplier Room", "Everything the buyer sees is computed from signed records and updates live.")
cells = [("w7-room-cred-commit.png", "Why the score is 70, and meeting promises checked against what happened"),
         ("w7-room-fin.png", "Financial health with a stress test, batch passports, cluster comparison"),
         ("w7-room-whatif.png", "What if a machine breaks? Restart cost, order impact, credibility"),
         ("w7-room-camera.png", "Live floor view: signed frames from the phone on each machine")]
for i, (f, c) in enumerate(cells):
    x, y = 0.4 + (i % 2) * 4.7, 1.42 + (i // 2) * 2.0
    pic(s, f, x, y, 4.5, 1.68)
    caption(s, x, y + 1.72, 4.5, c, align=PP_ALIGN.CENTER)

s = snap2
heading(s, "Snapshots of the prototype (2/3): the owner's Machine Doctor", "Which part fails next, what it would cost, and what to buy instead.")
pic(s, "w7-doctor-map.png", 0.4, 1.42, 3.7, 2.12)
caption(s, 0.4, 3.56, 3.7, "Wear map of the CNC lathe: each component's wear and days left", align=PP_ALIGN.CENTER)
pic(s, "w7-doctor-heat.png", 0.4, 3.86, 3.7, 0.87)
caption(s, 0.4, 4.76, 3.7, "22 months of signed faults per component", align=PP_ALIGN.CENTER)
pic(s, "w7-doctor-restart.png", 4.35, 1.42, 5.25, 0.95)
caption(s, 4.35, 2.4, 5.25, "Fix now in the Sunday window vs run to failure, per component", align=PP_ALIGN.CENTER)
pic(s, "w7-mini-hi.png", 4.35, 2.68, 5.25, 1.19)
caption(s, 4.35, 3.9, 5.25, "Candor Mini in Hinglish: \"Sasta bearing milega kya?\" (is there a cheaper bearing?)", align=PP_ALIGN.CENTER)
pic(s, "w7-doctor-market-ups.png", 4.35, 4.15, 5.25, 1.15, crop=(0, 0, 2560, 560))
caption(s, 4.35, 5.3, 5.25, "From the market: cheaper equivalent parts; upgrades that pay back", align=PP_ALIGN.CENTER)

s = snap3
heading(s, "Snapshots of the prototype (3/3): the evidence core", "One shift on real data, a tamper caught, and the buyer's own check.")
cells = [("floor-alert.jpg", "Factory Twin: CNC-01 flagged at 10:53 on real NASA signals"), ("pass-verify-bad.png", "Tampered batch: quarantined, claim withheld"),
         ("twin-attack.png", "Attack console: 7 live manipulations, all caught"), ("twin-batches.png", "B-0249 on a worn tool: +57% energy per good part"),
         ("w7-mini.png", "Candor Mini answers from signed records, with citations"), ("zk-dark.jpg", "Zero-knowledge carbon certificate, verified in the browser")]
for i, (f, c) in enumerate(cells):
    x, y = 0.4 + (i % 3) * 3.1, 1.42 + (i // 3) * 1.98
    pic(s, f, x, y, 2.95, 1.62)
    caption(s, x, y + 1.66, 2.95, c, align=PP_ALIGN.CENTER)

# 11 — performance / benchmarking ------------------------------------------------------------------------------------
s = S[10]
heading(s, "Prototype Performance report/Benchmarking", "Measured on the prototype. Signals are replayed public data; the history is synthetic and labelled.")
kpis = [("ρ 0.89", "Abnormal-condition score vs measured tool wear", "Spearman rank correlation, 14 NASA milling cases"),
        ("7 / 7", "Live attacks caught", "each by a named audit check, each with an automated test"),
        ("77%", "Candor Mini on unseen phrasings", "held-out templates; 99% on training; 19 intents"),
        ("< 1 ms", "Candor Mini inference on a CPU", "≈0.15 ms to classify; 77,843 params, 204 KB, no GPU"),
        ("70 → 59", "Credibility after one edited record", "visible in the buyer's room within one 6 s refresh"),
        ("+57%", "Energy per good part, worn tool", "B-0249 vs B-0248, same machine, same shift"),
        ("42 + 96", "Automated checks, all passing", "pytest tests + Playwright end-to-end journey checks"),
        ("524 / 0", "Mini questions asked / errors", "clean state and after every attack")]
for i, (big, t, d) in enumerate(kpis):
    x, y = 0.4 + (i % 4) * 2.32, 1.45 + (i // 4) * 1.48
    box(s, x, y, 2.18, 1.36)
    bar(s, x, y, 0.05, 1.36)
    text(s, x + 0.18, y + 0.1, 1.95, 0.45, big, size=20, color=RED, font=FS)
    text(s, x + 0.18, y + 0.6, 1.92, 0.35, t, size=8.5, color=INK, font=FM, line=1.0)
    text(s, x + 0.18, y + 0.96, 1.92, 0.38, d, size=7.5, color=GREY, line=1.0)
text(s, 0.4, 4.45, 9.2, 0.85, [
    [("Benchmarked against: ", {"font": FS, "color": INK}), "a spreadsheet or emailed PDF (no signature, editable without trace), a condition-monitoring dashboard "
     "(no link to batches, buyers or money), a bill-based carbon calculator (no machine evidence). Candor is the only one of the four where a buyer can "
     "re-check the number, and where an edit shows up live."],
    [("Not yet measured: ", {"font": FS, "color": INK}), "accuracy on a real plant, long-run drift and camera cycle counting under factory lighting. These are the pilot's first measurements."]],
    size=8.5, after=4, line=1.08)

# 12 — future development --------------------------------------------------------------------------------------------
s = S[11]
heading(s, "Additional Details/Future Development", "From one simulated factory to real plants, real buyers and a real verifier.")
cols = [("Next 90 days", ["Pilot in 3 Indore–Pithampur units, 15 machines", "Method review with an accredited verifier",
                          "Re-measure energy per good part, wear and credibility on real data", "Retrain Candor Mini on real operator and buyer questions"]),
        ("Next 12 months", ["CT clamps and PLC connectors (Modbus, OPC UA)", "Supplier roll-up: Scope 3 from suppliers' passports",
                            "Live parts prices from local suppliers in the Machine Doctor", "Regional-language voice questions and WhatsApp alerts"]),
        ("Honest limits today", ["The Twin's factory, orders, meetings and finances are synthetic; signals are replayed public data",
                                 "A signature proves who said it, not that it's true; calibration and cross-checks do that work",
                                 "Not a CBAM certificate, not an accredited verifier, not a credit rating"])]
for i, (h, items) in enumerate(cols):
    x = 0.4 + i * 3.1
    lim = i == 2
    box(s, x, 1.45, 2.95, 3.9, PINK if lim else SOFT, RGBColor(0xF0, 0xC8, 0xC8) if lim else LINE)
    bar(s, x, 1.45, 2.95, 0.05, RED if lim else INK)
    text(s, x + 0.17, 1.62, 2.65, 0.3, h, size=11, color=RED if lim else INK, font=FS)
    text(s, x + 0.17, 2.05, 2.65, 3.2, items, size=9, bullet=True, after=7, line=1.08)

# 13 — links ---------------------------------------------------------------------------------------------------------
s = S[12]
heading(s, "GitHub & Demo video URL", "Everything is public and runs without signing in.")
links = [("GITHUB (PUBLIC REPOSITORY)", GH, GH), ("DEMO VIDEO", YT, YT), ("LIVE PROTOTYPE (NO SIGN-IN)", LIVE, LIVE)]
for i, (k, v, u) in enumerate(links):
    y = 1.45 + i * 0.82
    box(s, 0.4, y, 9.2, 0.7)
    bar(s, 0.4, y, 0.05, 0.7)
    text(s, 0.62, y + 0.1, 5, 0.2, k, size=8, color=RED, font=FS)
    text(s, 0.62, y + 0.32, 8.8, 0.3, [[(v, {"link": u, "size": 13, "font": FM, "color": INK})]])
text(s, 0.4, 3.98, 9.2, 0.2, "TRY THESE PAGES", size=8, color=RED, font=FS)
pages = [("/buyer", "Supplier Room"), ("/doctor", "Machine Doctor"), ("/factory", "Factory Twin"), ("/camera?demo=1", "Camera witness"), ("/impact", "Who benefits")]
for i, (p, t) in enumerate(pages):
    x = 0.4 + i * 1.86
    box(s, x, 4.22, 1.76, 0.62, RGBColor(0xFF, 0xFF, 0xFF), LINE)
    text(s, x + 0.1, 4.28, 1.6, 0.2, t, size=9, color=INK, font=FS)
    text(s, x + 0.1, 4.52, 1.6, 0.2, [[(p, {"link": LIVE + p, "size": 8})]])
text(s, 0.4, 5.0, 9.2, 0.3, "Sign-in roles (Owner, Operator, Verifier, Bank) are one click each on the login page. Run locally: docker compose up, or pip install -r requirements.txt && uvicorn server.app:app.",
     size=8, color=MUTED)

# 14 — additional: who benefits, and what Candor is not ---------------------------------------------------------------
s = S[13]
heading(s, "Add as per the requirements: who benefits, and what Candor is not", "One signed record, eight beneficiaries.")
pic(s, "w7-impact.png", 0.4, 1.42, 4.9, 3.92, border=False)
text(s, 5.55, 1.45, 4.05, 0.25, "WHO BENEFITS", size=8, color=RED, font=FS)
text(s, 5.55, 1.7, 4.05, 2.1, [
    [("Owner ", {"font": FS, "color": INK}), "fixes the right part at the right time, cheaper"],
    [("Operators ", {"font": FS, "color": INK}), "get alerts in their language and a signed skill record"],
    [("Buyer ", {"font": FS, "color": INK}), "trusts the batch, and sees broken promises before they cost"],
    [("Banks & insurers ", {"font": FS, "color": INK}), "lend and insure on evidence"],
    [("Verifiers ", {"font": FS, "color": INK}), "sign faster from an evidence digest"],
    [("Parts makers, cluster, planet: ", {"font": FS, "color": INK}), "real demand, shared planning, honest carbon numbers"]],
    size=8.5, bullet=True, after=3, line=1.05)
box(s, 5.55, 3.95, 4.05, 1.38, PINK, RGBColor(0xF0, 0xC8, 0xC8))
text(s, 5.72, 4.05, 3.75, 0.2, "WHAT CANDOR IS NOT", size=8, color=RED, font=FS)
text(s, 5.72, 4.3, 3.75, 1.0, "Not a CBAM certificate. Not an accredited verifier. Not a credit rating. A signature proves who said it, "
     "not that it's true: that's why Candor audits, labels synthetic and declared data, and withholds claims that fail.", size=8.5, color=DARK, line=1.08)

for rel in prs.slide_master.part.rels.values():
    if rel.reltype.endswith("/theme"):
        th = etree.fromstring(rel.target_part.blob)
        for tag in ("a:hlink", "a:folHlink"):
            for e in th.iter(qn(tag)):
                for c in list(e):
                    e.remove(c)
                etree.SubElement(e, qn("a:srgbClr")).set("val", "C8102E")
        rel.target_part._blob = etree.tostring(th, xml_declaration=True, encoding="UTF-8", standalone=True)

prs.save(OUT)
print("wrote", OUT, len(prs.slides), "slides")
