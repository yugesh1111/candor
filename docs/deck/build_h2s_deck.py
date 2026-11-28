#!/usr/bin/env python3
"""Candor in the official BUILD 2036 Prototype Submission template (Hack2skill).

Opens docs/deck/BUILD2036_template.pptx and keeps its look: the same slide backgrounds and header band, the headings in
the template's own text boxes (Poppins Medium 16 pt, black, same position), body text in Poppins grey (#616161) and
dark-red round bullets (#980000), on white. Diagrams use only white boxes with thin outlines in those colours.
The snapshots slide is repeated three times (buyer, owner, evidence core). Every screenshot is the running prototype.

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
YT = os.environ.get("YOUTUBE_URL", "https://youtu.be/OeZDZ35YCwk")
LIVE, GH = "https://candor-build2036.onrender.com", "https://github.com/yugesh1111/candor"
IMG, TMP = ROOT / "docs/img", Path(tempfile.mkdtemp())

# the template's palette: black headings, grey body, dark-red bullets; thin grey rules
INK, GREY, MUTED, TITLE = RGBColor(0, 0, 0), RGBColor(0x61, 0x61, 0x61), RGBColor(0x8A, 0x8A, 0x8A), RGBColor(0x20, 0x27, 0x29)
DRED, LINE, WHITE = RGBColor(0x98, 0x00, 0x00), RGBColor(0xDD, 0xDD, 0xDD), RGBColor(0xFF, 0xFF, 0xFF)
F, FM = "Poppins", "Poppins Medium"
X0, XW, Y0 = 0.45, 9.1, 1.62          # content left, width, top (under the template's heading)


# ------------------------------------------------------------------ helpers
def text(s, x, y, w, h, paras, size=11, color=GREY, font=F, align=None, anchor=None, after=None, line=1.1, bullet=False):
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
                fo.color.rgb = o.get("color", DRED)
        if align is not None:
            para.alignment = align
        if after is not None:
            para.space_after = Pt(after)
        if line:
            para.line_spacing = line
        if bullet:                                   # the template's bullet: a dark-red ● hanging in the margin
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.2)))
            pPr.set("indent", str(-Inches(0.2)))
            c = etree.SubElement(etree.SubElement(pPr, qn("a:buClr")), qn("a:srgbClr"))
            c.set("val", "980000")
            etree.SubElement(pPr, qn("a:buSzPct")).set("val", "90000")
            etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Poppins")
            etree.SubElement(pPr, qn("a:buChar")).set("char", "●")
    return tb


def nostyle(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None:
        sh._element.remove(st)
    return sh


def box(s, x, y, w, h, line=LINE, lw=0.75, fill=WHITE, r=0.06):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = min(0.5, r / min(w, h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = line
    sh.line.width = Pt(lw)
    return nostyle(sh)


def rule(s, x, y, w, color=LINE, h=0.01):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = color
    sh.line.fill.background()
    return nostyle(sh)


def prep(name, maxw=1700, crop=None):
    im = Image.open(IMG / name).convert("RGB")
    if crop:
        im = im.crop(crop)
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    out = TMP / f"{Path(name).stem}_{abs(hash(crop)) % 10**6}.jpg"
    im.save(out, quality=86, optimize=True)
    return out, im.width / im.height


def pic(s, name, x, y, w=None, h=None, crop=None):
    """Place a screenshot; with both w and h it is fitted inside the box, centred."""
    path, ar = prep(name, crop=crop)
    if w and h:
        nw, nh = (h * ar, h) if w / h > ar else (w, w / ar)
        x, y, w, h = x + (w - nw) / 2, y + (h - nh) / 2, nw, nh
    elif w:
        h = w / ar
    else:
        w = h * ar
    p = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    p.line.color.rgb = LINE
    p.line.width = Pt(0.75)
    return x, y, w, h


def shot(s, name, x, y, w, h, cap, crop=None):
    pic(s, name, x, y, w, h, crop=crop)
    text(s, x, y + h + 0.05, w, 0.22, cap, size=9, color=GREY, align=PP_ALIGN.CENTER)


def arrow(s, x1, y1, x2, y2, color=DRED, w=1.25):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(w)
    te = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
    te.set("type", "triangle"), te.set("w", "med"), te.set("len", "med")
    nostyle(c)


def heading(s, title):
    """Keep the template's own heading box and style (Poppins Medium 16 pt, black); drop its instruction lines."""
    tb = next(sh for sh in s.shapes if sh.has_text_frame)
    p0 = tb.text_frame.paragraphs[0]
    p0.runs[0].text = title
    for r in p0.runs[1:]:
        p0._p.remove(r._r)
    for p in tb.text_frame.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    pPr = p0._p.get_or_add_pPr()
    for e in pPr.findall(qn("a:spcBef")):
        e.find(qn("a:spcPts")).set("val", "0") if e.find(qn("a:spcPts")) is not None else None
    tb.left, tb.top, tb.width, tb.height = Inches(0.34), Inches(1.0), Inches(9.32), Inches(0.5)


def label(s, x, y, w, t):
    text(s, x, y, w, 0.22, t, size=9.5, color=DRED, font=FM)


def subhead(s, x, y, w, t, size=12, h=0.3):
    text(s, x, y, w, h, t, size=size, color=INK, font=FM, line=1.0)


def duplicate(prs, src):
    """Copy a slide (background picture and heading box) to the end of the deck."""
    new = prs.slides.add_slide(src.slide_layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    rmap = {rid: new.part.relate_to(rel.target_part, rel.reltype) for rid, rel in src.part.rels.items() if "image" in rel.reltype}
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
vals = {"Team Name": "Candor", "Team Leader Name": "Amritha S", "Problem Statement": "A buyer in Europe says “prove it”. What can a small factory show?"}
for sh in s.shapes:
    if sh.has_text_frame:
        key = sh.text_frame.text.split(":")[0].strip()
        if key in vals:
            r = sh.text_frame.paragraphs[0].add_run()
            r.text = " " + vals[key]
            r.font.name, r.font.size, r.font.color.rgb = F, Pt(13 if key == "Problem Statement" else 15), GREY
text(s, 6.6, 3.55, 3.0, 1.05, [[("Manufacturing Renaissance track", {"size": 10, "color": MUTED})],
                             [("Demo video", {"link": YT, "font": FM, "size": 11})],
                             [("Live prototype", {"link": LIVE, "font": FM, "size": 11})],
                             [("GitHub repository", {"link": GH, "font": FM, "size": 11})]], after=3, align=PP_ALIGN.RIGHT)

# 2 — brief ----------------------------------------------------------------------------------------------------------
s = S[1]
heading(s, "Brief about the Prototype:")
text(s, X0, Y0, 4.85, 1.0,
     "Candor is a factory evidence layer for small Indian exporters. Every machine reading, energy reading, camera frame "
     "and promise made in a buyer meeting is signed where it happens and chained to the record before it, so it can't "
     "be changed quietly later.", size=11, line=1.15)
text(s, X0, Y0 + 1.15, 4.85, 2.5, [
    [("For the buyer, the Supplier Room: ", {"font": FM, "color": INK}), "a live credibility score for the supplier, real order progress, promises kept or broken, and financial health."],
    [("For the owner, the Machine Doctor: ", {"font": FM, "color": INK}), "which part will fail next, what a breakdown would cost, and cheaper replacement parts."],
    [("Candor Mini: ", {"font": FM, "color": INK}), "our own small AI model. Ask in English, Hindi or Hinglish; it answers only from the signed record."],
    [("Tamper-evident: ", {"font": FM, "color": INK}), "if anyone edits a record, the auditor flags it and the buyer sees the supplier's score fall at once."]],
    size=10.5, bullet=True, after=6, line=1.1)
shot(s, "w7-room.png", 5.55, Y0 + 0.05, 4.0, 2.5, "The Supplier Room: what the buyer sees, live")

# 3 — opportunity ----------------------------------------------------------------------------------------------------
s = S[2]
heading(s, "Opportunity")
cols = [("How is it different from existing ideas?", [
            "Machine-monitoring tools watch machines. Carbon tools use monthly bills. Neither gives a buyer proof they can check.",
            "Candor ties each reading to a batch, an order and a rupee value, and signs it at the source.",
            "The buyer checks the proof in their own browser instead of trusting a PDF."]),
        ("How will it solve the problem?", [
            "A ₹5,000 phone on each machine and a clamp-on meter per plant record the whole shift.",
            "An auditor runs 10 checks for edits, replays, gaps and backdating, and holds back any claim that fails.",
            "Owners get the Machine Doctor; buyers get the Supplier Room."]),
        ("USP of the proposed solution", [
            "Every number points to the signed records behind it.",
            "Seven tampering attacks are shown live, and each one is caught.",
            "Our own small AI model, offline, in English, Hindi and Hinglish.",
            "About ₹40,000 for a five-machine unit."])]
for i, (h, items) in enumerate(cols):
    x = X0 + i * 3.1
    rule(s, x, Y0, 2.9, DRED, 0.03)
    subhead(s, x, Y0 + 0.14, 2.9, h, size=12, h=0.5)
    text(s, x, Y0 + 0.75, 2.9, 2.9, items, size=10.5, bullet=True, after=7, line=1.1)

# 4 — features -------------------------------------------------------------------------------------------------------
s = S[3]
heading(s, "List of features offered by the solution")
groups = [("FOR THE BUYER: SUPPLIER ROOM", [("Credibility score", "0–100, from seven signed parts"), ("Promise tracker", "Meeting promises, auto-checked"),
                                         ("Real order progress", "Counts only verified production"), ("Financial health", "Measured vs declared; stress test"),
                                         ("What-if simulator", "If a part fails: cost, delay, trust")]),
          ("FOR THE OWNER: MACHINE DOCTOR", [("Wear map", "Wear and days left for every part"), ("Fault history", "22 months of faults vs the cluster"),
                                          ("Restart & repair cost", "Fix this Sunday vs break mid-order"), ("Cheaper parts", "OEM, equivalent or rebuilt; best value"),
                                          ("Upgrades that pay back", "Payback from metered energy")]),
          ("REAL LIFE, AI AND EVERYONE", [("Camera witness", "A phone camera signs what it sees"), ("Live floor view", "Real camera or animated twin"),
                                          ("Candor Mini", "Our own AI model, in Hindi and English"), ("Cluster comparison", "Your score vs anonymous peers"),
                                          ("Who-benefits map", "Eight stakeholders, one record")])]
n = 1
for g, (gt, items) in enumerate(groups):
    x = X0 + g * 3.1
    label(s, x, Y0, 2.95, gt)
    for k, (t, d) in enumerate(items):
        y = Y0 + 0.32 + k * 0.6
        text(s, x, y, 2.95, 0.25, [[(f"{n:02d}  ", {"font": FM, "color": DRED}), (t, {"font": FM, "color": INK})]], size=11)
        text(s, x + 0.36, y + 0.25, 2.6, 0.22, d, size=9.5)
        n += 1
rule(s, X0, 4.98, XW)
text(s, X0, 5.04, XW, 0.32, [[("Also in the prototype: ", {"font": FM, "color": INK}),
     "Factory Twin on real NASA and UCI data · signed, chained evidence ledger · energy and CO₂e per batch · 10-check auditor · "
     "7 live attacks · buyer passport · independent verifier · zero-knowledge certificate · phone sensor"]], size=8.5)

# 5 — process flow & use cases ---------------------------------------------------------------------------------------
s = S[4]
heading(s, "Process flow diagram & use cases")
steps = [("Capture", "Phone, camera, meter and operator scans"), ("Sign", "Signed on the device, at the source"),
         ("Chain", "Each record linked to the one before"), ("Analyse", "Wear, energy per part, order progress"),
         ("Audit", "10 checks; a failure blocks the claim"), ("Judge", "Credibility, promises, finance, cost"),
         ("Share", "The buyer's room and batch passports"), ("Act", "Fix the right part; the buyer orders again")]
BW, BH, GAP = 2.0, 0.88, 0.37
for i, (t, d) in enumerate(steps):
    row = i // 4
    col = i % 4 if row == 0 else 3 - i % 4
    x, y = X0 + col * (BW + GAP), Y0 + 0.03 + row * 1.2
    box(s, x, y, BW, BH, DRED if i == 4 else LINE, 1.25 if i == 4 else 0.75)
    text(s, x + 0.14, y + 0.1, BW - 0.25, 0.25, [[(f"{i + 1}  ", {"color": DRED}), (t, {"color": INK})]], size=11, font=FM)
    text(s, x + 0.14, y + 0.4, BW - 0.25, 0.45, d, size=9, line=1.05)
    if row == 0 and col < 3:
        arrow(s, x + BW + 0.04, y + BH / 2, x + BW + GAP - 0.04, y + BH / 2)
    if i == 3:
        arrow(s, x + BW / 2, y + BH + 0.03, x + BW / 2, y + 1.2 - 0.03)
    if row == 1 and col > 0:
        arrow(s, x - 0.04, y + BH / 2, x - GAP + 0.04, y + BH / 2)
label(s, X0, 4.07, XW, "USE CASES")
actors = [("Factory owner", "Sees which part fails next and buys the cheaper equivalent"), ("Operator", "Gets alerts in Hindi; every action carries their name"),
          ("EU buyer", "Watches the Supplier Room and checks each batch passport"), ("Verifier", "Signs an evidence summary that voids if the evidence changes"),
          ("Bank & cluster", "Lend and benchmark on scores, never on raw data")]
for i, (t, d) in enumerate(actors):
    x = X0 + i * 1.84
    subhead(s, x, 4.33, 1.7, t, size=10.5, h=0.25)
    text(s, x, 4.6, 1.7, 0.75, d, size=9, line=1.05)

# 6 — wireframes / screens -------------------------------------------------------------------------------------------
s = S[5]
heading(s, "Wireframes/Mock diagrams of the proposed solution")
screens = [("w7-room.png", "Supplier Room (buyer)"), ("w7-doctor.png", "Machine Doctor (owner)"), ("w7-camera.png", "Camera witness (real life)"),
           ("floor-wide.jpg", "Factory Twin (one shift, real data)"), ("w7-mini.png", "Candor Mini (ask in plain language)"), ("w7-impact.png", "Who benefits")]
for i, (f, c) in enumerate(screens):
    shot(s, f, X0 + (i % 3) * 3.1, Y0 + (i // 3) * 1.86, 2.9, 1.5, c)

# 7 — architecture ---------------------------------------------------------------------------------------------------
s = S[6]
heading(s, "Architecture diagram of the proposed solution")
L1, M1, R1, CW, MW = X0, 3.2, 7.2, 2.35, 3.7
label(s, L1, Y0, CW, "ON THE FACTORY FLOOR")
label(s, M1, Y0, MW, "CANDOR SERVER (FastAPI, Docker)")
label(s, R1, Y0, CW, "WHO SEES WHAT")
for i, t in enumerate(["Phone on each machine: vibration, sound, camera", "Clamp-on energy meter and a small edge box",
                       "Operator terminal: batches, quality, meeting notes", "Demo: Factory Twin replaying NASA and UCI data"]):
    y = Y0 + 0.32 + i * 0.85
    box(s, L1, y, CW, 0.72)
    text(s, L1 + 0.12, y, CW - 0.24, 0.72, t, size=9.5, color=TITLE, anchor=MSO_ANCHOR.MIDDLE, line=1.05)
box(s, M1, Y0 + 0.32, MW, 3.27, DRED, 1.0)
mods = [("Ingest", "checks signature and order"), ("Ledger", "hash chain, daily Merkle anchor"), ("Analytics", "wear, energy per part, CO₂e"),
        ("Auditor", "10 checks, quarantine"), ("Trust engines", "credibility, promises, finance, what-if"), ("Candor Mini", "our AI model; answers cite records")]
for i, (t, d) in enumerate(mods):
    x, y = M1 + 0.15 + (i % 2) * 1.72, Y0 + 0.47 + (i // 2) * 1.02
    box(s, x, y, 1.6, 0.88)
    text(s, x + 0.1, y + 0.1, 1.42, 0.25, t, size=10, color=INK, font=FM)
    text(s, x + 0.1, y + 0.38, 1.42, 0.48, d, size=8.5, line=1.05)
for i, t in enumerate(["Owner: Machine Doctor and alerts", "Buyer: Supplier Room and passports, checked in the browser",
                       "Verifier: signs the evidence", "Bank and cluster: scores only, never raw data"]):
    y = Y0 + 0.32 + i * 0.85
    box(s, R1, y, CW, 0.72)
    text(s, R1 + 0.12, y, CW - 0.24, 0.72, t, size=9.5, color=TITLE, anchor=MSO_ANCHOR.MIDDLE, line=1.05)
arrow(s, L1 + CW + 0.05, Y0 + 1.95, M1 - 0.05, Y0 + 1.95)
arrow(s, M1 + MW + 0.05, Y0 + 1.95, R1 - 0.05, Y0 + 1.95)

# 8 — technologies ---------------------------------------------------------------------------------------------------
s = S[7]
heading(s, "Technologies to be used in the solution:")
rows = [("Backend", "Python, FastAPI, SQLite, Docker on Render"),
        ("Security", "Ed25519 signatures, SHA-256 hash chains, Merkle anchoring, OpenTimestamps"),
        ("Zero knowledge", "circom and snarkjs (Groth16 proofs), W3C Verifiable Credentials"),
        ("Analytics", "NumPy: machine baselines, wear from fault history, cost and risk models"),
        ("Candor Mini", "Our own small language model, trained in NumPy (77,843 parameters, 204 KB)"),
        ("Data", "NASA Milling and UCI Steel Industry Energy datasets; a synthetic 22-month history"),
        ("Frontend", "Plain JavaScript, SVG and Canvas, WebCrypto, phone camera, light and dark themes"),
        ("Testing", "pytest (42 tests) and a Playwright browser journey (96 checks)")]
for i, (k, v) in enumerate(rows):
    y = Y0 + i * 0.45
    text(s, X0, y + 0.1, 1.9, 0.3, k, size=11, color=INK, font=FM)
    text(s, X0 + 2.0, y + 0.1, XW - 2.0, 0.3, v, size=10.5)
    rule(s, X0, y + 0.44, XW)

# 9 — cost -----------------------------------------------------------------------------------------------------------
s = S[8]
heading(s, "Estimated implementation cost:")
subhead(s, X0, Y0, 4.2, "One five-machine unit")
for i, (k, v) in enumerate([("5 Android phones (sensor and camera)", "₹25,000"), ("Clamp-on meter and edge box", "₹15,000"),
                            ("Candor server (open source)", "₹0"), ("Cloud server and anchoring", "≈ ₹1,500 / month"), ("Setup time", "about a day")]):
    y = Y0 + 0.42 + i * 0.4
    text(s, X0, y, 2.9, 0.3, k, size=10.5)
    text(s, X0 + 2.8, y, 1.4, 0.3, v, size=10.5, color=INK, font=FM, align=PP_ALIGN.RIGHT)
rule(s, X0, Y0 + 2.48, 4.2)
text(s, X0, Y0 + 2.6, 4.2, 0.45, "≈ ₹40,000 one-time", size=20, color=DRED, font=FM)
text(s, X0, Y0 + 3.15, 4.2, 0.5, "Indian retail prices. Business model: a monthly subscription per machine.", size=9, color=MUTED)
rule(s, 4.95, Y0, 0.01, LINE, 3.6)
XR = 5.35
subhead(s, XR, Y0, 4.2, "Our ask: ₹3 lakh for a 90-day pilot")
text(s, XR, Y0 + 0.36, 4.2, 0.3, "3 factories · 15 machines · Indore–Pithampur", size=10.5)
for i, (k, v) in enumerate([("Hardware for 15 machines", "₹1.2 L"), ("Installation and support", "₹1.0 L"),
                            ("Method review by an accredited verifier", "₹0.6 L"), ("Cloud, anchoring, domain", "₹0.2 L")]):
    y = Y0 + 0.82 + i * 0.4
    text(s, XR, y, 3.1, 0.3, k, size=10.5)
    text(s, XR + 3.0, y, 1.2, 0.3, v, size=10.5, color=INK, font=FM, align=PP_ALIGN.RIGHT)
rule(s, XR, Y0 + 2.48, 4.2)
text(s, XR, Y0 + 2.6, 4.2, 1.0, "Outcome: real batches and passports in real buyers' hands, and energy per good part measured before and after.",
     size=10.5, line=1.1)

# 10 — snapshots (three slides) --------------------------------------------------------------------------------------
s = S[9]
heading(s, "Snapshots of the prototype (1/3): Supplier Room, for the buyer")
cells = [("w7-room-cred-commit.png", "How the credibility score is built, and which promises were kept"),
         ("w7-room-fin.png", "Financial health with a stress test, batch passports, peer comparison"),
         ("w7-room-whatif.png", "What if a machine breaks? Cost, order delay and trust impact"),
         ("w7-room-camera.png", "Live floor view: signed frames from the phone on each machine")]
for i, (f, c) in enumerate(cells):
    shot(s, f, X0 + (i % 2) * 4.65, Y0 + (i // 2) * 1.86, 4.45, 1.5, c)

s = snap2
heading(s, "Snapshots of the prototype (2/3): Machine Doctor, for the owner")
shot(s, "w7-doctor-map.png", X0, Y0, 3.7, 2.0, "Wear map: each part's wear and days left")
shot(s, "w7-doctor-heat.png", X0, Y0 + 2.38, 3.7, 0.85, "22 months of faults, part by part")
shot(s, "w7-doctor-restart.png", 4.4, Y0, 5.15, 0.88, "Fix now in the Sunday window vs run it until it breaks")
shot(s, "w7-mini-hi.png", 4.4, Y0 + 1.2, 5.15, 1.08, "Candor Mini in Hinglish: \"Is there a cheaper bearing?\"")
shot(s, "w7-doctor-market-ups.png", 4.4, Y0 + 2.62, 5.15, 0.88, "Cheaper parts from the market, and upgrades that pay back", crop=(0, 0, 2560, 560))

s = snap3
heading(s, "Snapshots of the prototype (3/3): the evidence core")
cells = [("floor-alert.jpg", "Factory Twin: CNC-01 flagged at 10:53"), ("pass-verify-bad.png", "Tampered batch quarantined"),
         ("twin-attack.png", "Seven live attacks, all caught"), ("twin-batches.png", "Worn tool: +57% energy per good part"),
         ("w7-mini.png", "Candor Mini answers from signed records"), ("zk-dark.jpg", "Zero-knowledge certificate")]
for i, (f, c) in enumerate(cells):
    shot(s, f, X0 + (i % 3) * 3.1, Y0 + (i // 3) * 1.86, 2.9, 1.5, c)

# 11 — performance / benchmarking ------------------------------------------------------------------------------------
s = S[10]
heading(s, "Prototype Performance report/Benchmarking")
C1, C2, C3 = X0, X0 + 3.25, X0 + 4.85
for x, t in ((C1, "WHAT WE MEASURED"), (C2, "RESULT"), (C3, "HOW")):
    label(s, x, Y0, 3.0, t)
rule(s, X0, Y0 + 0.27, XW, DRED, 0.015)
rows = [("Machine-health score vs real tool wear", "0.89", "rank correlation over 14 NASA milling cases (1.0 is perfect)"),
        ("Tampering attacks caught", "7 of 7", "each by a named audit check, each with an automated test"),
        ("Tampering shown to the buyer", "within 6 s", "one edited record lowers the supplier's credibility score, here from 70 to 59 out of 100"),
        ("Cost of a skipped tool change", "+57%", "more energy per good part: batch B-0249 (worn tool) vs B-0248"),
        ("Candor Mini on new wordings", "77%", "correct on questions phrased in ways it never saw in training"),
        ("Candor Mini speed and size", "< 1 ms", "per question on an ordinary CPU; 77,843 parameters, 204 KB"),
        ("Candor Mini robustness", "0 errors", "524 questions, on a clean factory and after every attack"),
        ("Automated tests", "138 pass", "42 unit tests and 96 browser checks on the live site")]
for i, (m, r, h) in enumerate(rows):
    y = Y0 + 0.33 + i * 0.38
    text(s, C1, y, 3.1, 0.38, m, size=10, color=INK, font=FM, anchor=MSO_ANCHOR.MIDDLE)
    text(s, C2, y, 1.5, 0.38, r, size=13, color=DRED, font=FM, anchor=MSO_ANCHOR.MIDDLE)
    text(s, C3, y, XW - (C3 - X0), 0.38, h, size=9, anchor=MSO_ANCHOR.MIDDLE, line=1.0)
    rule(s, X0, y + 0.37, XW)
text(s, X0, 5.08, XW, 0.25, "Measured on the prototype, with replayed public data and a synthetic factory history. A real pilot will measure these again.",
     size=8.5, color=MUTED)

# 12 — future development --------------------------------------------------------------------------------------------
s = S[11]
heading(s, "Additional Details/Future Development")
cols = [("Next 90 days", ["Pilot in 3 Indore–Pithampur units, 15 machines", "Method review with an accredited verifier",
                          "Measure energy per good part, wear and credibility on real data", "Retrain Candor Mini on real questions from operators and buyers"]),
        ("Next 12 months", ["Connectors for factory controllers (Modbus, OPC UA)", "Suppliers' passports rolled up for buyers' Scope 3 reports",
                            "Live parts prices from local suppliers", "Voice questions in regional languages; WhatsApp alerts"]),
        ("Honest limits today", ["The demo factory, its orders, meetings and finances are synthetic; the machine signals are real public data",
                                 "A signature proves who said something, not that it is true; that is why Candor audits",
                                 "Not a CBAM certificate, not an accredited verifier, not a credit rating"])]
for i, (h, items) in enumerate(cols):
    x = X0 + i * 3.1
    rule(s, x, Y0, 2.9, DRED, 0.03)
    subhead(s, x, Y0 + 0.14, 2.9, h)
    text(s, x, Y0 + 0.58, 2.9, 3.0, items, size=10.5, bullet=True, after=7, line=1.1)

# 13 — links ---------------------------------------------------------------------------------------------------------
s = S[12]
heading(s, "GitHub & Demo video URL")
for i, (k, u) in enumerate([("GitHub repository (public)", GH), ("Demo video", YT), ("Live prototype (no sign-in)", LIVE)]):
    y = Y0 + i * 0.62
    text(s, X0, y + 0.14, 2.8, 0.3, k, size=11, color=INK, font=FM)
    text(s, X0 + 2.9, y + 0.1, 6.2, 0.35, [[(u, {"link": u, "size": 14, "font": FM})]])
    rule(s, X0, y + 0.58, XW)
label(s, X0, Y0 + 2.05, XW, "PAGES TO TRY ON THE LIVE PROTOTYPE")
pages = [("Supplier Room", "/buyer"), ("Machine Doctor", "/doctor"), ("Factory Twin", "/factory"), ("Camera witness", "/camera?demo=1"), ("Who benefits", "/impact")]
for i, (t, p) in enumerate(pages):
    x = X0 + i * 1.84
    text(s, x, Y0 + 2.35, 1.75, 0.25, t, size=10.5, color=INK, font=FM)
    text(s, x, Y0 + 2.62, 1.75, 0.25, [[(p, {"link": LIVE + p, "size": 10})]])
text(s, X0, Y0 + 3.15, XW, 0.4, "Sign-in roles (owner, operator, verifier, bank) are one click each on the login page.", size=9.5, color=MUTED)

# 14 — additional: who benefits, and what Candor is not ---------------------------------------------------------------
s = S[13]
heading(s, "Who benefits, and what Candor is not")
pic(s, "w7-impact.png", X0, Y0, 4.6, 3.68)
XR = 5.3
label(s, XR, Y0, 4.25, "WHO BENEFITS")
text(s, XR, Y0 + 0.3, 4.25, 2.0, [
    [("Owner: ", {"font": FM, "color": INK}), "fixes the right part at the right time, for less"],
    [("Operators: ", {"font": FM, "color": INK}), "alerts in their language, a signed skill record"],
    [("Buyer: ", {"font": FM, "color": INK}), "trusts each batch, sees broken promises early"],
    [("Banks and insurers: ", {"font": FM, "color": INK}), "lend and insure on evidence"],
    [("Verifiers: ", {"font": FM, "color": INK}), "sign faster, from an evidence summary"],
    [("Cluster and planet: ", {"font": FM, "color": INK}), "shared planning, honest carbon numbers"]],
    size=10, bullet=True, after=3, line=1.05)
rule(s, XR, Y0 + 2.45, 4.25, DRED, 0.03)
label(s, XR, Y0 + 2.58, 4.25, "WHAT CANDOR IS NOT")
text(s, XR, Y0 + 2.88, 4.25, 0.8, "Not a CBAM certificate, not an accredited verifier, not a credit rating. "
     "It makes a factory's claims checkable, and holds back any claim whose evidence fails.", size=10, line=1.1)

# hyperlinks in the template's dark red
for rel in prs.slide_master.part.rels.values():
    if rel.reltype.endswith("/theme"):
        th = etree.fromstring(rel.target_part.blob)
        for tag in ("a:hlink", "a:folHlink"):
            for e in th.iter(qn(tag)):
                for c in list(e):
                    e.remove(c)
                etree.SubElement(e, qn("a:srgbClr")).set("val", "980000")
        rel.target_part._blob = etree.tostring(th, xml_declaration=True, encoding="UTF-8", standalone=True)

prs.save(OUT)
print("wrote", OUT, len(prs.slides), "slides")
