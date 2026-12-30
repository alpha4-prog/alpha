#!/usr/bin/env python3
"""Build the Kora Hanga Pitchfest deck (10 slides, 16:9) and speaker notes.

Outputs:
  docs/pitch-deck/kora-hanga-pitchfest.pptx
  docs/pitch-deck/speaker-notes.md

Run:  backend/.venv/bin/python scripts/build_pitch_deck.py
Requires python-pptx and Pillow.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
DECK_DIR = ROOT / "docs" / "pitch-deck"
ASSETS = DECK_DIR / "assets"
OUT_PPTX = DECK_DIR / "kora-hanga-pitchfest.pptx"
OUT_NOTES = DECK_DIR / "speaker-notes.md"

GREEN = RGBColor(0x17, 0x3F, 0x35)
GREEN_DARK = RGBColor(0x0F, 0x2C, 0x25)
GREEN_MID = RGBColor(0x22, 0x59, 0x4B)
GREEN_SOFT = RGBColor(0xE3, 0xEF, 0xEA)
GOLD = RGBColor(0xE8, 0xA3, 0x3D)
GOLD_DARK = RGBColor(0xC9, 0x85, 0x1F)
GOLD_SOFT = RGBColor(0xFB, 0xEF, 0xD9)
CREAM = RGBColor(0xFA, 0xF6, 0xEE)
CREAM_DARK = RGBColor(0xF2, 0xEC, 0xDF)
PAPER = RGBColor(0xFF, 0xFD, 0xF8)
INK = RGBColor(0x15, 0x22, 0x1E)
INK_2 = RGBColor(0x3F, 0x4E, 0x48)
MUTED = RGBColor(0x6B, 0x78, 0x73)
RED = RGBColor(0xB8, 0x43, 0x2F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

DISPLAY = "Georgia"
BODY = "Calibri"

W = Inches(13.333)
H = Inches(7.5)

prs = Presentation()
prs.slide_width = W
prs.slide_height = H
BLANK = prs.slide_layouts[6]

NOTES: list[str] = []


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def new_slide(bg=CREAM):
    slide = prs.slides.add_slide(BLANK)
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
    rect.fill.solid()
    rect.fill.fore_color.rgb = bg
    rect.line.fill.background()
    rect.shadow.inherit = False
    return slide


def rect(slide, x, y, w, h, fill, line=None, radius: bool = True, line_w: float = 1.0):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        x, y, w, h,
    )
    if radius:
        try:
            shape.adjustments[0] = 0.08
        except Exception:
            pass
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
    shape.shadow.inherit = False
    return shape


def circle(slide, x, y, d, fill, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y, d, d)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.5)
    shape.shadow.inherit = False
    return shape


def text(slide, x, y, w, h, runs, *, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0, space_after=0, margins=(0, 0, 0, 0)):
    """runs: list of paragraphs; each paragraph is a list of (text, {font opts}) or a single dict."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Emu(m) for m in margins]
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        items = para if isinstance(para, list) else [para]
        for item in items:
            if isinstance(item, str):
                item = (item, {})
            content, opts = item
            r = p.add_run()
            r.text = content
            f = r.font
            f.name = opts.get("font", BODY)
            f.size = Pt(opts.get("size", 16))
            f.bold = opts.get("bold", False)
            f.italic = opts.get("italic", False)
            f.color.rgb = opts.get("color", INK)
    return tb


def eyebrow(slide, label, color=GOLD_DARK, y=0.52):
    text(slide, Inches(0.7), Inches(y), Inches(9), Inches(0.3), [[(label.upper(), {"size": 11.5, "bold": True, "color": color})]])


def slide_title(slide, title, subtitle=None, *, color=GREEN, y=0.86, size=34, dark=False):
    runs = []
    if isinstance(title, str):
        runs = [[(title, {"font": DISPLAY, "size": size, "bold": True, "color": color})]]
    else:
        runs = title
    text(slide, Inches(0.7), Inches(y), Inches(11.9), Inches(0.95), runs, spacing=0.95)
    if subtitle:
        text(
            slide, Inches(0.7), Inches(y + 0.98), Inches(11.2), Inches(0.5),
            [[(subtitle, {"size": 15, "color": RGBColor(0xE6, 0xEE, 0xEA) if dark else INK_2})]],
        )


def footer(slide, number: int, dark: bool = False):
    col = RGBColor(0x9F, 0xB5, 0xAC) if dark else MUTED
    text(slide, Inches(0.7), Inches(7.05), Inches(4), Inches(0.3), [[("kora.", {"font": DISPLAY, "size": 13, "bold": True, "color": GOLD if dark else GREEN})]])
    text(
        slide, Inches(9.7), Inches(7.05), Inches(2.93), Inches(0.3),
        [[(f"Hanga Pitchfest 2026  ·  {number:02d} / 10", {"size": 9.5, "color": col})]],
        align=PP_ALIGN.RIGHT,
    )


def add_notes(slide, notes: str):
    slide.notes_slide.notes_text_frame.text = notes
    NOTES.append(notes)


def pill(slide, x, y, w, h, label, fill, color, *, size=12, bold=True, line=None):
    rect(slide, x, y, w, h, fill, line=line)
    text(
        slide, x, y, w, h,
        [[(label, {"size": size, "bold": bold, "color": color})]],
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
    )


def card(slide, x, y, w, h, *, fill=PAPER, line=RGBColor(0xDE, 0xD7, 0xC8)):
    return rect(slide, x, y, w, h, fill, line=line)


# ===========================================================================
# Slide 1 — Title
# ===========================================================================
s = new_slide(GREEN_DARK)
# decorative circles
circle(s, Inches(10.2), Inches(-1.6), Inches(5.2), GREEN_MID)
circle(s, Inches(11.6), Inches(4.9), Inches(3.4), RGBColor(0x1C, 0x4B, 0x3F))
circ = circle(s, Inches(10.7), Inches(1.4), Inches(1.5), GOLD)
text(s, Inches(10.95), Inches(1.62), Inches(1.0), Inches(1.05), [[("10–20%", {"font": DISPLAY, "size": 20, "bold": True, "color": GREEN_DARK})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, Inches(10.9), Inches(2.45), Inches(1.1), Inches(0.3), [[("down today", {"size": 9, "bold": True, "color": GREEN_DARK})]], align=PP_ALIGN.CENTER)

text(s, Inches(0.8), Inches(0.62), Inches(4), Inches(0.4), [[("kora.", {"font": DISPLAY, "size": 22, "bold": True, "color": GOLD})]])
text(s, Inches(0.8), Inches(1.5), Inches(9.5), Inches(0.35), [[("PAY-AS-YOU-EARN ASSET FINANCING  ·  KIGALI, RWANDA", {"size": 12, "bold": True, "color": GOLD})]])
text(
    s, Inches(0.8), Inches(1.95), Inches(9.8), Inches(2.4),
    [
        [("Own the tool.", {"font": DISPLAY, "size": 66, "bold": True, "color": WHITE})],
        [("Grow the work.", {"font": DISPLAY, "size": 66, "bold": True, "italic": True, "color": GOLD})],
    ],
    spacing=0.92,
)
text(
    s, Inches(0.8), Inches(4.55), Inches(8.4), Inches(1.0),
    [[("Hire-purchase for productive assets. Small businesses, traders and gig workers pay 10–20% today and clear the rest in daily or weekly MoMo instalments — from what the tool earns.", {"size": 17, "color": RGBColor(0xDD, 0xE7, 0xE2)})]],
    spacing=1.1,
)
line = rect(s, Inches(0.8), Inches(5.95), Inches(2.2), Inches(0.04), GOLD, radius=False)
text(s, Inches(0.8), Inches(6.18), Inches(8), Inches(0.4), [[("Hanga Pitchfest 2026  ·  Kigali  ·  [Founder name], Founder & CEO", {"size": 13, "bold": True, "color": WHITE})]])
text(s, Inches(0.8), Inches(6.55), Inches(8), Inches(0.4), [[("hello@kora.rw  ·  kora.rw  ·  Demo: full stack runs locally (Next.js · Python · PostgreSQL)", {"size": 11, "color": RGBColor(0x9F, 0xB5, 0xAC)})]])
add_notes(
    s,
    "TIMING 0:00–0:25 (25s)\n"
    "Open: 'In Rwanda, the tool is not the problem — the deposit is. Kora lets a tailor, a juice-bar owner or a moto rider own that tool by paying 10 to 20 percent today, then daily or weekly mobile-money instalments from what it earns. Own the tool. Grow the work.'\n"
    "Keep this short; the next slide names the customer's pain.",
)

# ===========================================================================
# Slide 2 — Problem
# ===========================================================================
s = new_slide()
eyebrow(s, "The problem")
slide_title(s, [[("The tool is not the problem. ", {"font": DISPLAY, "size": 34, "bold": True, "color": GREEN}), ("The deposit is.", {"font": DISPLAY, "size": 34, "bold": True, "italic": True, "color": GOLD_DARK})]])
text(s, Inches(0.7), Inches(1.78), Inches(8.6), Inches(0.5), [[("A blender, freezer or smartphone pays for itself. But the people who could put it to work cannot get the money to buy it.", {"size": 15, "color": INK_2})]])

# three stat cards
cards = [
    ("RWF 300k–2M", "Price of a livelihood", "One productive asset sits just out of reach for a tailor, juice seller or courier who already has customers."),
    ("15–20%+", "Bank interest + land title", "Traditional banks ask for land-title collateral and a payslip. Most informal traders have neither."),
    ("Month-end", "Loans don't match daily pay", "Rent, stock and school fees are weekly. A monthly repayment does not fit how the money comes in."),
]
for i, (big, head, body) in enumerate(cards):
    x = Inches(0.7 + i * 4.03)
    card(s, x, Inches(2.55), Inches(3.83), Inches(2.55))
    text(s, x + Inches(0.3), Inches(2.78), Inches(3.3), Inches(0.6), [[(big, {"font": DISPLAY, "size": 30, "bold": True, "color": GOLD_DARK})]])
    text(s, x + Inches(0.3), Inches(3.42), Inches(3.3), Inches(0.4), [[(head, {"size": 15, "bold": True, "color": GREEN})]])
    text(s, x + Inches(0.3), Inches(3.82), Inches(3.3), Inches(1.1), [[(body, {"size": 12.5, "color": INK_2})]], spacing=1.05)

rect(s, Inches(0.7), Inches(5.4), Inches(11.93), Inches(1.35), GOLD_SOFT)
text(
    s, Inches(1.05), Inches(5.55), Inches(11.2), Inches(1.05),
    [
        [("“I could finish the order in one week. I just needed the machine.”", {"font": DISPLAY, "size": 22, "italic": True, "color": GREEN})],
        [("The customer we are building for  —  and the Hanga Pitchfest judges' question: why can't she get the RWF 520,000 sewing machine today?", {"size": 11.5, "bold": True, "color": GOLD_DARK})],
    ],
    spacing=1.0,
)
footer(s, 2)
add_notes(
    s,
    "TIMING 0:25–1:05 (40s)\n"
    "The customer is not short of work — she is short of the tool. Assets cost RWF 300,000 to 2,000,000. Banks want land title and charge 15 to 20 percent plus. And even if she qualified, a monthly loan does not match daily or weekly income. That mismatch is the opening for Kora.\n"
    "Use the quote as a story: one week of orders would pay for the machine if she could buy it today.",
)

# ===========================================================================
# Slide 3 — Solution
# ===========================================================================
s = new_slide()
eyebrow(s, "The solution")
slide_title(s, [[("Pay as you earn. ", {"font": DISPLAY, "size": 34, "bold": True, "color": GREEN}), ("Own it at the end.", {"font": DISPLAY, "size": 34, "bold": True, "italic": True, "color": GOLD_DARK})]])
text(s, Inches(0.7), Inches(1.78), Inches(7.0), Inches(0.5), [[("Kora partners with Kigali distributors and finances the tool in four clear steps.", {"size": 15, "color": INK_2})]])

steps = [
    ("01", "Pick a tool", "Smartphones, tablets, e-motos, blenders, freezers, sewing machines, solar kits — RWF 320k to 1.45M in the pilot."),
    ("02", "Check in, in 3 steps", "National ID, 6-month MoMo cashflow, one guarantor on WhatsApp. No land title. No payslip."),
    ("03", "Collect from the distributor", "Pay 10–20% down, sign the hire-purchase agreement, walk out with the tool the same day."),
    ("04", "Pay daily or weekly. Own it.", "MoMo instalments from what the tool earns. Title transfers on the final payment."),
]
for i, (num, head, body) in enumerate(steps):
    y = Inches(2.5 + i * 1.06)
    circle(s, Inches(0.72), y + Inches(0.04), Inches(0.52), GREEN)
    text(s, Inches(0.72), y + Inches(0.04), Inches(0.52), Inches(0.52), [[(num, {"size": 12, "bold": True, "color": GOLD})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, Inches(1.45), y - Inches(0.02), Inches(5.9), Inches(0.35), [[(head, {"font": DISPLAY, "size": 17, "bold": True, "color": GREEN})]])
    text(s, Inches(1.45), y + Inches(0.33), Inches(6.0), Inches(0.62), [[(body, {"size": 12, "color": INK_2})]], spacing=1.0)

# example plan card
card_x = Inches(8.05)
rect(s, card_x, Inches(2.35), Inches(4.58), Inches(4.35), GREEN)
text(s, card_x + Inches(0.35), Inches(2.58), Inches(3.9), Inches(0.3), [[("A REAL PILOT PLAN  ·  COMMERCIAL BLENDER", {"size": 10.5, "bold": True, "color": GOLD})]])
text(s, card_x + Inches(0.35), Inches(2.95), Inches(3.9), Inches(0.4), [[("RWF 320,000 cash price", {"size": 15, "bold": True, "color": WHITE})]])
text(s, card_x + Inches(0.35), Inches(3.42), Inches(3.9), Inches(0.4), [[("Pay today", {"size": 11.5, "color": RGBColor(0xBF, 0xD3, 0xCB)})]])
text(s, card_x + Inches(0.35), Inches(3.66), Inches(3.9), Inches(0.7), [[("RWF 48,000", {"font": DISPLAY, "size": 34, "bold": True, "color": GOLD})]])
text(s, card_x + Inches(0.35), Inches(4.42), Inches(3.9), Inches(0.4), [[("Then, every week for 9 months", {"size": 11.5, "color": RGBColor(0xBF, 0xD3, 0xCB)})]])
text(s, card_x + Inches(0.35), Inches(4.66), Inches(3.9), Inches(0.65), [[("RWF 8,764 / week", {"font": DISPLAY, "size": 28, "bold": True, "color": WHITE})]])
text(
    s, card_x + Inches(0.35), Inches(5.42), Inches(3.95), Inches(0.85),
    [
        [("36 payments · last payment RWF 8,780", {"size": 11, "color": RGBColor(0xC8, 0xDA, 0xD3)})],
        [("Flat 16% service charge (RWF 43,520) · total cost RWF 363,520 · no hidden fees", {"size": 11, "color": RGBColor(0xC8, 0xDA, 0xD3)})],
    ],
    spacing=1.05,
)
text(s, card_x + Inches(0.35), Inches(6.33), Inches(4.0), Inches(0.3), [[("15% down  ·  9 months  ·  weekly MoMo", {"size": 10.5, "bold": True, "color": GOLD})]])
footer(s, 3)
add_notes(
    s,
    "TIMING 1:05–1:55 (50s)\n"
    "Four steps. Pick a tool, apply in three steps with the National ID, six months of MoMo history and one guarantor. Pay 10 to 20 percent down and collect from the distributor. Then pay daily or weekly through MoMo and own it on the last payment.\n"
    "Walk through the blender example: RWF 48,000 today, RWF 8,764 a week for 36 weeks, flat 16 percent service charge, total RWF 363,520. Every number is fixed in RWF before she applies — no hidden fees.",
)

# ===========================================================================
# Slide 4 — Product (live demo)
# ===========================================================================
s = new_slide()
eyebrow(s, "The product  ·  built and running")
slide_title(s, "A working MVP, not a mock-up", "Customer web app and operations console, running end to end on Next.js, Python and PostgreSQL.")
# screenshots
s.shapes.add_picture(str(ASSETS / "dashboard.png"), Inches(0.7), Inches(2.5), width=Inches(6.0))
rect(s, Inches(0.7), Inches(2.5), Inches(6.0), Inches(0.0), None, radius=False)
text(s, Inches(0.7), Inches(6.52), Inches(6.0), Inches(0.3), [[("Customer dashboard: locked device, amount to unlock, one-tap MoMo payment.", {"size": 10.5, "color": MUTED})]])
s.shapes.add_picture(str(ASSETS / "lockouts.png"), Inches(6.95), Inches(2.55), width=Inches(5.7))
text(s, Inches(6.95), Inches(6.52), Inches(5.7), Inches(0.3), [[("Operations console: device protection, grace period, audit trail, daily check.", {"size": 10.5, "color": MUTED})]])

text(s, Inches(7.4), Inches(0.55), Inches(5.2), Inches(0.3), [[("DEMO DATA: 3 customers · 7 assets · 4 contracts · 3 pending applications", {"size": 9.5, "bold": True, "color": GREEN})]], align=PP_ALIGN.RIGHT)
footer(s, 4)
add_notes(
    s,
    "TIMING 1:55–2:35 (40s)\n"
    "This is not a slideware idea. The MVP is built and runs end to end: the customer app on the left shows a real locked-device state with a one-tap MoMo payment that unlocks it instantly; the ops console on the right controls the lockout engine with a two-day grace period and an audit trail.\n"
    "Behind it: Next.js front end, FastAPI and PostgreSQL, a scoring engine, a hire-purchase schedule generator, Paypack and MDM adapter layers with mock modes for the demo. If there is Wi-Fi in the room, offer a 30-second live look at the login screen.",
)

# ===========================================================================
# Slide 5 — De-risking & moat
# ===========================================================================
s = new_slide(GREEN_DARK)
eyebrow(s, "De-risking & moat", color=GOLD)
slide_title(s, [[("De-risked by design. ", {"font": DISPLAY, "size": 34, "bold": True, "color": WHITE}), ("Not by collateral.", {"font": DISPLAY, "size": 34, "bold": True, "italic": True, "color": GOLD})]], dark=True)
text(s, Inches(0.7), Inches(1.85), Inches(11.0), Inches(0.45), [[("Two asset types, two protection layers, one legal structure.", {"size": 15, "color": RGBColor(0xD5, 0xE2, 0xDD)})]])

moats = [
    ("DIGITAL TOOLS", "Paused when late. Unlocked when paid.",
     ["Smartphones, tablets, e-motos: remote device management.",
      "No lock during the 2-day grace period.",
      "MoMo payment covers overdue → device unlocks instantly.",
      "No access to the customer's personal content."], GREEN_MID, GOLD),
    ("PHYSICAL TOOLS", "No black box? No problem.",
     ["Blenders, freezers, sewing machines, solar kits.",
      "Six-month MoMo cashflow score, not a payslip.",
      "One guarantor on record before approval.",
      "Cooperative and community follow-up; title stays with Kora."], PAPER, GREEN),
    ("LEGAL STRUCTURE", "Hire-purchase, not a loan.",
     ["Kora keeps title until the final instalment clears.",
      "Transparent flat service charge, fixed in RWF.",
      "Partner with a licensed SACCO/MFI at scale for regulated lending.",
      "Every contract, payment and device event is logged."], GREEN_MID, GOLD),
]
for i, (chip, head, bullets, fill, accent) in enumerate(moats):
    x = Inches(0.7 + i * 4.03)
    dark = i != 1
    rect(s, x, Inches(2.55), Inches(3.83), Inches(3.95), fill, line=None if dark else RGBColor(0xDE, 0xD7, 0xC8))
    pill(s, x + Inches(0.28), Inches(2.8), Inches(1.95), Inches(0.36), chip, accent, GREEN_DARK if dark else WHITE, size=9.5)
    text(s, x + Inches(0.28), Inches(3.32), Inches(3.3), Inches(0.75), [[(head, {"font": DISPLAY, "size": 19, "bold": True, "color": WHITE if dark else GREEN})]], spacing=0.95)
    runs = []
    for b in bullets:
        runs.append([("•  " + b, {"size": 11.5, "color": RGBColor(0xE0, 0xEA, 0xE6) if dark else INK_2})])
    text(s, x + Inches(0.28), Inches(4.22), Inches(3.3), Inches(2.1), runs, spacing=1.02, space_after=7)

text(s, Inches(0.7), Inches(6.66), Inches(11.9), Inches(0.3), [[("0 land titles required  ·  credit decision in under 1 business day  ·  unlock in minutes after payment", {"size": 11.5, "bold": True, "color": GOLD})]])
footer(s, 5, dark=True)
add_notes(
    s,
    "TIMING 2:35–3:25 (50s)\n"
    "This is the moat. For digital assets — phones, tablets, e-motos — we can pause the device after a two-day grace period and unlock it the moment the overdue amount is paid by MoMo. We do not touch the customer's personal data.\n"
    "Physical tools have no black box, so we use three layers that already exist in the community: a six-month MoMo cashflow score, one guarantor, and cooperative follow-up. And legally this is hire-purchase: Kora keeps title until the last instalment, with a licensed SACCO or MFI partner as we scale into regulated balance-sheet lending.",
)

# ===========================================================================
# Slide 6 — Pilot plan & traction
# ===========================================================================
s = new_slide()
eyebrow(s, "30-day Kigali launch")
slide_title(s, "Pilot first. Then proof.", "What is done, what happens in the next 30 days, and the numbers that unlock the next stage.")
card(s, Inches(0.7), Inches(2.28), Inches(5.8), Inches(4.45))
text(s, Inches(1.0), Inches(2.5), Inches(5.2), Inches(0.3), [[("ALREADY BUILT", {"size": 11, "bold": True, "color": GOLD_DARK})]])
done = [
    "Full-stack MVP: customer app, ops console, API, PostgreSQL schema",
    "3-step onboarding, scoring, schedule generator, quotes",
    "MoMo (Paypack) and MDM lockout adapters with safe mock modes",
    "Daily overdue job: reminders day 1/2/3 then weekly, lock after 2-day grace",
    "Demo data: 4 Kigali distributors, 7 assets, 4 contracts, 3 pending applications",
]
for i, item in enumerate(done):
    y = Inches(2.9 + i * 0.62)
    circle(s, Inches(1.0), y + Inches(0.06), Inches(0.16), GOLD)
    text(s, Inches(1.3), y - Inches(0.04), Inches(4.95), Inches(0.6), [[(item, {"size": 12.5, "color": INK_2})]], spacing=1.0)
text(s, Inches(1.0), Inches(6.05), Inches(5.2), Inches(0.55), [[("In demo mode today; live Paypack, MDM and WhatsApp credentials are the next switch.", {"size": 10.5, "italic": True, "color": MUTED})]], spacing=1.0)

card(s, Inches(6.76), Inches(2.28), Inches(2.8), Inches(4.45), fill=GREEN)
text(s, Inches(7.0), Inches(2.5), Inches(2.35), Inches(0.3), [[("NEXT 30 DAYS", {"size": 11, "bold": True, "color": GOLD})]])
launch = [
    ("1", "MoU with 1 Kigali distributor holding pilot stock"),
    ("2", "Finance the first 5–10 assets from a RWF 1.5M–3.0M pool"),
    ("3", "Automate reminders + MoMo/Paypack collections"),
    ("4", "RDB registration and 3+ distributor LOIs"),
    ("5", "Measure on-time repayment and customer income lift"),
]
for i, (n, item) in enumerate(launch):
    y = Inches(2.92 + i * 0.74)
    text(s, Inches(7.0), y, Inches(0.3), Inches(0.3), [[(n, {"font": DISPLAY, "size": 15, "bold": True, "color": GOLD})]])
    text(s, Inches(7.32), y - Inches(0.02), Inches(2.05), Inches(0.7), [[(item, {"size": 11.5, "color": WHITE})]], spacing=1.0)

card(s, Inches(9.76), Inches(2.28), Inches(2.87), Inches(4.45))
text(s, Inches(10.0), Inches(2.5), Inches(2.4), Inches(0.3), [[("PILOT SCORECARD", {"size": 11, "bold": True, "color": GOLD_DARK})]])
score = [
    ("> 90%", "on-time repayment"),
    ("≤ 2.5%", "net credit loss"),
    ("5–10", "assets financed"),
    ("≤ 1 day", "decision, same-day release"),
    ("+30%", "income lift by month 3"),
]
for i, (big, label) in enumerate(score):
    y = Inches(2.92 + i * 0.72)
    text(s, Inches(10.0), y - Inches(0.05), Inches(2.4), Inches(0.4), [[(big, {"font": DISPLAY, "size": 22, "bold": True, "color": GREEN})]])
    text(s, Inches(10.0), y + Inches(0.36), Inches(2.45), Inches(0.3), [[(label, {"size": 11, "color": MUTED})]])
footer(s, 6)
add_notes(
    s,
    "TIMING 3:25–4:10 (45s)\n"
    "We are honest about where we are: the product is built and tested end to end in demo mode. In the next 30 days we sign one Kigali distributor, finance the first five to ten assets from a RWF 1.5 to 3 million pool, switch on live Paypack collections and WhatsApp reminders, register with RDB and collect three or more distributor letters of intent.\n"
    "The scorecard on the right is what we hold ourselves to: above 90 percent on-time repayment, net credit loss at or below 2.5 percent, and a measured income lift for customers by month three.",
)

# ===========================================================================
# Slide 7 — Business model & unit economics
# ===========================================================================
s = new_slide()
eyebrow(s, "Business model & unit economics")
slide_title(s, "Two revenue lines. One asset.", "Per average financed asset of RWF 620,000: 15% down, 9 months, 16% flat service charge, weekly MoMo.")
# left: bar chart built with shapes
card(s, Inches(0.7), Inches(2.35), Inches(7.2), Inches(4.4))
bars = [
    ("Gross revenue", 130_820, GREEN, "Service charge RWF 84,320 + distributor commission RWF 46,500"),
    ("Direct costs — pilot funded", 45_848, RED, "Payment fees RWF 10,565 · expected loss RWF 15,283 · field cost RWF 20,000"),
    ("Contribution — pilot pool (0% cost of funds)", 84_972, GOLD_DARK, "65% of gross revenue"),
    ("Contribution — scale (16% p.a. cost of funds)", 53_352, GOLD_DARK, "41% of gross revenue"),
]
max_v = 140_000
bar_x0 = Inches(3.25)
bar_w = Inches(3.55)
for i, (label, value, color, note) in enumerate(bars):
    y = Inches(2.68 + i * 1.0)
    text(s, Inches(0.98), y - Inches(0.04), Inches(2.2), Inches(0.5), [[(label, {"size": 11, "bold": True, "color": INK})]], spacing=0.95)
    text(s, Inches(0.98), y + Inches(0.36), Inches(2.2), Inches(0.3), [[(note, {"size": 7.5, "color": MUTED})]], spacing=0.95)
    rect(s, bar_x0, y, bar_w, Inches(0.34), CREAM_DARK, radius=False)
    rect(s, bar_x0, y, int(bar_w * value / max_v), Inches(0.34), color, radius=False)
    text(s, bar_x0 + int(bar_w * value / max_v) + Inches(0.08), y - Inches(0.02), Inches(1.25), Inches(0.36), [[(f"RWF {value:,.0f}", {"size": 11, "bold": True, "color": GREEN})]])

# right: KPI strip
kpis = [
    ("RWF 130,820", "Revenue per asset"),
    ("RWF 84,972 → 53,352", "Contribution: pilot pool → scale funding"),
    ("29 assets / month", "To cover RWF 1.55M monthly opex"),
    ("61 assets · RWF 18.3M", "Year-1 plan: portfolio at month 12"),
]
for i, (big, label) in enumerate(kpis):
    y = Inches(2.35 + i * 1.12)
    card(s, Inches(8.12), y, Inches(4.51), Inches(1.0), fill=GOLD_SOFT if i == 1 else PAPER)
    text(s, Inches(8.35), y + Inches(0.12), Inches(4.1), Inches(0.4), [[(big, {"font": DISPLAY, "size": 20, "bold": True, "color": GREEN})]])
    text(s, Inches(8.35), y + Inches(0.56), Inches(4.1), Inches(0.3), [[(label, {"size": 11, "color": INK_2})]])
text(s, Inches(8.12), Inches(6.84), Inches(4.55), Inches(0.25), [[("Year-1 cash need RWF 27.5M  ·  operating investment RWF 10.8M", {"size": 8.5, "color": MUTED})]])
footer(s, 7)
add_notes(
    s,
    "TIMING 4:10–5:00 (50s)\n"
    "We earn two ways on every asset: a flat service charge of 12 to 20 percent on the amount financed, and a five to ten percent distributor commission on the cash price. On the average RWF 620,000 asset that is RWF 130,820 of revenue.\n"
    "After mobile-money fees, expected credit loss and field cost, the pilot pool keeps about RWF 85,000 per asset — a 65 percent contribution margin. Once we borrow working capital at 16 percent, the contribution is still RWF 53,000, or 41 percent. That covers RWF 1.55 million monthly operating cost at about 29 assets a month. In year one the plan finances 61 assets and ends with an RWF 18.3 million portfolio, funded by RWF 27.5 million of pool, grant and seed capital.",
)

# ===========================================================================
# Slide 8 — Market & regional scalability
# ===========================================================================
s = new_slide()
eyebrow(s, "Market & regional scalability")
slide_title(s, [[("Built in Kigali. ", {"font": DISPLAY, "size": 34, "bold": True, "color": GREEN}), ("Ready for the region.", {"font": DISPLAY, "size": 34, "bold": True, "italic": True, "color": GOLD_DARK})]])
text(s, Inches(0.7), Inches(1.8), Inches(11.5), Inches(0.4), [[("One platform, local rails. Payments, reminders and lockout are adapters — not rewrites.", {"size": 15, "color": INK_2})]])

card(s, Inches(0.7), Inches(2.35), Inches(5.55), Inches(4.35), fill=GREEN_DARK)
text(s, Inches(1.0), Inches(2.58), Inches(4.9), Inches(0.3), [[("A KIGALI BOTTOM-UP (ILLUSTRATIVE)", {"size": 11, "bold": True, "color": GOLD})]])
text(s, Inches(1.0), Inches(2.92), Inches(4.95), Inches(0.4), [[("Rwanda first: 250,000 active informal businesses in Kigali (estimate)", {"size": 12, "color": RGBColor(0xD5, 0xE2, 0xDD)})]], spacing=1.0)
rows = [
    ("1%", "finance one RWF 620k productive asset per year → 2,500 assets"),
    ("RWF 1.55B", "annual origination from that 1% alone"),
    ("RWF 327M", "revenue pool at RWF 130,820 per asset"),
    ("RWF 1.3B+", "revenue if 5% of Kigali's informal businesses finance a tool each year"),
]
for i, (big, desc) in enumerate(rows):
    y = Inches(3.5 + i * 0.76)
    text(s, Inches(1.0), y - Inches(0.02), Inches(1.64), Inches(0.4), [[(big, {"font": DISPLAY, "size": 17.5, "bold": True, "color": GOLD})]])
    text(s, Inches(2.72), y + Inches(0.04), Inches(3.3), Inches(0.6), [[(desc, {"size": 11.5, "color": WHITE})]], spacing=1.0)
text(s, Inches(1.0), Inches(6.28), Inches(5.0), Inches(0.3), [[("Illustrative estimate from a 250k informal-business base — not third-party research.", {"size": 8.5, "italic": True, "color": RGBColor(0x9F, 0xB5, 0xAC)})]])

regions = [
    ("RWANDA", "Kigali", "MTN MoMo · Airtel Money (Paypack)", "Pilot live", GREEN, GOLD),
    ("UGANDA", "Kampala", "MTN MoMo · Airtel Money", "Phase 2", PAPER, GREEN),
    ("KENYA", "Nairobi", "M-Pesa", "Phase 2", PAPER, GREEN),
    ("TANZANIA · DRC", "Dar es Salaam · Kinshasa", "Local mobile money rails", "Phase 3", PAPER, GREEN),
]
for i, (country, city, rail, phase, fill, accent) in enumerate(regions):
    y = Inches(2.35 + i * 1.03)
    dark = i == 0
    card(s, Inches(6.5), y, Inches(6.13), Inches(0.95), fill=fill, line=None if dark else RGBColor(0xDE, 0xD7, 0xC8))
    text(s, Inches(6.78), y + Inches(0.12), Inches(2.6), Inches(0.3), [[(country, {"font": DISPLAY, "size": 17, "bold": True, "color": WHITE if dark else GREEN})]])
    text(s, Inches(6.78), y + Inches(0.48), Inches(4.0), Inches(0.3), [[(f"{city}  ·  {rail}", {"size": 10.5, "color": RGBColor(0xC8, 0xDA, 0xD3) if dark else MUTED})]])
    pill(s, Inches(10.9), y + Inches(0.27), Inches(1.45), Inches(0.38), phase, GOLD if dark else GREEN_SOFT, GREEN_DARK if dark else GREEN, size=10)
text(s, Inches(6.5), Inches(6.46), Inches(6.15), Inches(0.5), [[("Why it travels: the scoring rule, the hire-purchase template and the ops console stay the same. Each new market adds a mobile-money rail, a lockout partner and distributor MoUs.", {"size": 11, "color": INK_2})]], spacing=1.0)
footer(s, 8)
add_notes(
    s,
    "TIMING 5:00–5:35 (35s)\n"
    "Start with the number on the left, and label it as a bottom-up estimate: if Kigali has around 250,000 active informal businesses and just one percent finance a RWF 620,000 asset a year, that is 2,500 assets, RWF 1.55 billion of origination and a RWF 327 million revenue pool — in one city. At five percent it is over RWF 1.3 billion of revenue.\n"
    "The same playbook then travels to Kampala, Nairobi, Dar es Salaam and Kinshasa. Only the mobile-money rail changes — M-Pesa in Kenya, MTN and Airtel elsewhere. The scoring, the contract and the console stay the same.",
)

# ===========================================================================
# Slide 9 — The ask
# ===========================================================================
s = new_slide()
eyebrow(s, "The ask")
slide_title(s, [[("RWF 20M to turn a pilot into ", {"font": DISPLAY, "size": 32, "bold": True, "color": GREEN}), ("a portfolio.", {"font": DISPLAY, "size": 32, "bold": True, "italic": True, "color": GOLD_DARK})]])
text(s, Inches(0.7), Inches(1.78), Inches(11.5), Inches(0.4), [[("RWF 20M after the 30-day pilot, plus three distributor introductions and mentorship from the Hanga network.", {"size": 14.5, "color": INK_2})]])

card(s, Inches(0.7), Inches(2.32), Inches(5.7), Inches(4.35))
text(s, Inches(1.0), Inches(2.54), Inches(5.1), Inches(0.3), [[("USE OF FUNDS  ·  RWF 20,000,000", {"size": 11, "bold": True, "color": GOLD_DARK})]])
uses = [
    ("Portfolio capital (ring-fenced)", "RWF 12.0M", "60%", "Finances growth from the 10 pilot assets to ~60, alongside early pilot collections."),
    ("Team & operations", "RWF 5.0M", "25%", "Collections officer, customer support, field agent, transport, office, audit."),
    ("Product, legal & compliance", "RWF 3.0M", "15%", "Paypack live integration, MDM partner, NIDA/statement checks, counsel review, data-protection registration."),
]
for i, (label, amount, pct, desc) in enumerate(uses):
    y = Inches(2.98 + i * 1.2)
    rect(s, Inches(1.0), y + Inches(0.06), Inches(0.14), Inches(0.55), [GREEN, GOLD, GREEN_MID][i], radius=False)
    text(s, Inches(1.3), y - Inches(0.02), Inches(3.1), Inches(0.32), [[(label, {"size": 13, "bold": True, "color": GREEN})]])
    text(s, Inches(4.6), y - Inches(0.02), Inches(1.55), Inches(0.32), [[(amount, {"font": DISPLAY, "size": 16, "bold": True, "color": GREEN})]], align=PP_ALIGN.RIGHT)
    text(s, Inches(1.3), y + Inches(0.3), Inches(4.85), Inches(0.62), [[(desc, {"size": 11, "color": INK_2})]], spacing=1.0)

card(s, Inches(6.62), Inches(2.32), Inches(6.01), Inches(2.35), fill=GREEN)
text(s, Inches(6.9), Inches(2.52), Inches(5.4), Inches(0.3), [[("WHAT IT BUYS  ·  12-MONTH MILESTONES", {"size": 11, "bold": True, "color": GOLD})]])
milestones = [
    "61 assets financed  ·  RWF 18.3M live portfolio",
    "3 distributor partners  ·  > 90% on-time  ·  ≤ 2.5% net loss",
    "Live Paypack collections and WhatsApp reminders switched on",
    "One SACCO/MFI facility term sheet for regulated lending",
]
for i, m in enumerate(milestones):
    y = Inches(2.92 + i * 0.4)
    text(s, Inches(6.9), y, Inches(5.45), Inches(0.35), [[("✓  " + m, {"size": 11.5, "color": WHITE})]], spacing=1.0)

card(s, Inches(6.62), Inches(4.85), Inches(6.01), Inches(1.82))
text(s, Inches(6.9), Inches(5.02), Inches(5.4), Inches(0.3), [[("TEAM  ·  [FOUNDER NAME], FOUNDER & CEO", {"size": 11, "bold": True, "color": GOLD_DARK})]])
text(s, Inches(6.9), Inches(5.36), Inches(5.45), Inches(1.2), [[("Operator with [X years] in [fintech / retail / lending] in Rwanda. Backed by [advisor], [SACCO / MFI partner] and a Kigali distributor network. Hiring: collections officer, field agent, credit analyst. [Replace with your team and photo.]", {"size": 11, "color": INK_2})]], spacing=1.02)
footer(s, 9)
add_notes(
    s,
    "TIMING 5:35–6:10 (35s)\n"
    "We are asking for RWF 20 million after the pilot: 60 percent ring-fenced for the loan book, 25 percent for the collections and support team, 15 percent for live integrations, legal and compliance. In 12 months that buys 61 financed assets, an RWF 18.3 million live portfolio, three distributor partners, above 90 percent on-time repayment and one SACCO or MFI facility term sheet for regulated lending.\n"
    "Replace the team block with your real names and experience before pitching. Ask the room for three distributor introductions and mentorship as well as the capital.",
)

# ===========================================================================
# Slide 10 — Close
# ===========================================================================
s = new_slide(GREEN_DARK)
circle(s, Inches(9.9), Inches(-1.9), Inches(5.6), GREEN_MID)
circle(s, Inches(11.3), Inches(5.0), Inches(3.2), RGBColor(0x1C, 0x4B, 0x3F))
text(s, Inches(0.8), Inches(0.62), Inches(4), Inches(0.4), [[("kora.", {"font": DISPLAY, "size": 22, "bold": True, "color": GOLD})]])
text(s, Inches(0.8), Inches(1.35), Inches(9.5), Inches(0.35), [[("THE NEXT 12 MONTHS", {"size": 12, "bold": True, "color": GOLD})]])
text(
    s, Inches(0.8), Inches(1.78), Inches(10.5), Inches(1.9),
    [
        [("Own the tool.", {"font": DISPLAY, "size": 60, "bold": True, "color": WHITE})],
        [("Grow the work.", {"font": DISPLAY, "size": 60, "bold": True, "italic": True, "color": GOLD})],
    ],
    spacing=0.92,
)
roadmap = [
    ("30 DAYS", "1 distributor · 5–10 assets · RWF 1.5–3M pool · RDB registered"),
    ("12 MONTHS", "61 assets · RWF 18.3M portfolio · 3 distributors · SACCO/MFI term sheet"),
    ("REGION", "Kampala and Nairobi in Phase 2; Dar es Salaam and Kinshasa in Phase 3"),
]
for i, (phase, desc) in enumerate(roadmap):
    x = Inches(0.8 + i * 4.05)
    rect(s, x, Inches(4.35), Inches(3.78), Inches(1.35), GREEN_MID)
    text(s, x + Inches(0.25), Inches(4.52), Inches(3.3), Inches(0.3), [[(phase, {"size": 11, "bold": True, "color": GOLD})]])
    text(s, x + Inches(0.25), Inches(4.86), Inches(3.35), Inches(0.75), [[(desc, {"size": 11.5, "color": RGBColor(0xE0, 0xEA, 0xE6)})]], spacing=1.0)
text(s, Inches(0.8), Inches(6.15), Inches(11.0), Inches(0.45), [[("Kora keeps title to each tool until the final instalment is paid. Built in Kigali, for Rwanda's work.", {"size": 14, "color": RGBColor(0xD5, 0xE2, 0xDD)})]])
text(s, Inches(0.8), Inches(6.62), Inches(11.0), Inches(0.35), [[("[Founder name]  ·  hello@kora.rw  ·  +250 788 000 000  ·  kora.rw", {"size": 12, "bold": True, "color": WHITE})]])
add_notes(
    s,
    "TIMING 6:10–6:30 (20s)\n"
    "Close with the vision in one breath: in 30 days we prove it with ten assets; in 12 months, sixty-one assets and the data to unlock a SACCO facility; and then the same playbook goes to Kampala, Nairobi, Dar es Salaam and Kinshasa.\n"
    "'Own the tool. Grow the work.' Then stop talking and invite questions. Have the live demo and the finance model open in tabs for Q&A.",
)

# ---------------------------------------------------------------------------
deck = DECK_DIR
deck.mkdir(parents=True, exist_ok=True)
prs.save(OUT_PPTX)

# Speaker notes markdown
titles = [
    "Slide 1 — Title: Own the tool. Grow the work.",
    "Slide 2 — The problem: the tool is not the problem, the deposit is",
    "Slide 3 — The solution: pay as you earn, own it at the end",
    "Slide 4 — The product: a working MVP, not a mock-up",
    "Slide 5 — De-risking & moat: designed for trust, not collateral",
    "Slide 6 — 30-day Kigali launch: pilot first, then proof",
    "Slide 7 — Business model & unit economics",
    "Slide 8 — Market & regional scalability",
    "Slide 9 — The ask: RWF 20M for 12 months",
    "Slide 10 — Close: roadmap and contact",
]
lines = [
    "# Kora — Hanga Pitchfest 2026 · Speaker notes",
    "",
    "**Total time:** about 6 minutes 30 seconds for a 7-minute slot. If you have 5 minutes, cut slides 6 and 8 to 20 seconds each and skip the roadmap detail on slide 10.",
    "**Before you pitch:** replace `[Founder name]`, team details and contact numbers; open the live demo login and `docs/finance/unit-economics.xlsx` in browser tabs for Q&A; rights are in `docs/legal/`.",
    "",
    "| Slide | Time | Say this in one line |",
    "|---|---|---|",
    "| 1 | 0:00–0:25 | Own the tool. Grow the work. |",
    "| 2 | 0:25–1:05 | Banks want land title; Kora wants cashflow. |",
    "| 3 | 1:05–1:55 | RWF 48,000 today, RWF 8,764 a week, own it in 9 months. |",
    "| 4 | 1:55–2:35 | It is already built and runs end to end. |",
    "| 5 | 2:35–3:25 | Pause late digital tools; score and guarantee physical ones; keep title. |",
    "| 6 | 3:25–4:10 | 30 days, one distributor, 5–10 assets, 90% on time. |",
    "| 7 | 4:10–5:00 | RWF 130k revenue and an RWF 85k pilot contribution per asset. |",
    "| 8 | 5:00–5:35 | One Kigali city, RWF 327M revenue pool at 1% penetration. |",
    "| 9 | 5:35–6:10 | RWF 20M buys 61 assets and the SACCO term sheet. |",
    "| 10 | 6:10–6:30 | 30 days, 12 months, the region. |",
    "",
    "---",
    "",
]
for t, note in zip(titles, NOTES):
    lines.append(f"## {t}")
    lines.append("")
    lines.append(note.replace("TIMING ", "**TIMING** ").replace("\n", "  \n"))
    lines.append("")
lines += [
    "---",
    "",
    "## Likely questions and short answers",
    "",
    "**How do you know customers will pay?**  \nOn-time repayment is the pilot's first KPI (>90%). Digital tools can be paused after a 2-day grace period and unlock when paid; physical tools rely on the six-month MoMo cashflow score, a guarantor and community follow-up. Our model assumes a 2.5% net credit loss and the sensitivity sheet tests up to 8%.",
    "",
    "**Is remote device locking legal in Rwanda?**  \nThe hire-purchase agreement includes a narrow, consented device-management clause limited to pausing non-essential functions after the grace period, with no access to personal content. The draft is in docs/legal/ and must be reviewed by Rwandan counsel before launch; the clause is written to exclude emergency services and data collection.",
    "",
    "**Is this a bank or lending?**  \nNo. Kora is a hire-purchase platform: we buy the tool and keep title until the last instalment. At scale we intend to partner with a licensed SACCO or MFI for regulated balance-sheet lending, which is also the route to a cheaper cost of funds.",
    "",
    "**Why 16% flat and not an interest rate?**  \nA flat service charge of 12–20% over 6–12 months is fixed in RWF before the customer applies, with no hidden fees, and the total cost is shown in the calculator. The model's annualised revenue yield on the amount financed is about 33%, which covers payment fees, loss and cost of funds.",
    "",
    "**How is the RWF 3M pilot pool used?**  \nIt ring-fences asset stock: with an average RWF 620,000 asset and 15% down, about RWF 500,000 of cash is needed per asset at onboarding, so the RWF 3M pool supports 5–6 assets before early collections recycle. The operating grant is kept separate from the asset pool.",
    "",
    "**What does Paypack / the MDM partner need to integrate?**  \nPaypack: collections via cash-in and a signed webhook to /api/payments/webhook. MDM: a signed JSON webhook with lock/unlock actions and a device identifier. Both adapters are implemented and switch on by environment variable — details are in docs/api-specs.md.",
    "",
    "**What if a distributor does not pay commission?**  \nCommission is set off against the wholesale price before Kora pays, so it is collected at source; the MoU template (docs/legal/distributor-mou.md) makes this explicit.",
    "",
]
OUT_NOTES.write_text("\n".join(lines), encoding="utf-8")
print(f"Wrote {OUT_PPTX.relative_to(ROOT)} ({len(prs.slides)} slides)")
print(f"Wrote {OUT_NOTES.relative_to(ROOT)}")
