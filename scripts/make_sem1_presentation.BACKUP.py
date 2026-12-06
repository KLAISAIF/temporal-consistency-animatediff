"""Generate the Semester-1 presentation (≤ 8 minutes).

Slide deck = 12 slides, ~40 seconds each = ~8 minutes total.
Style: Arial, navy/mid-blue theme matching the institutional reports.
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUT = Path(__file__).resolve().parents[1] / "reports" / "semester1_presentation.pptx"

# Palette
NAVY = RGBColor(0x1F, 0x38, 0x64)
MIDBLUE = RGBColor(0x2E, 0x5C, 0x99)
BG = RGBColor(0xF8, 0xFA, 0xFC)
INK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x16, 0xA3, 0x4A)
AMBER = RGBColor(0xD9, 0x77, 0x06)
RED = RGBColor(0xDC, 0x26, 0x26)

prs = Presentation()
prs.slide_width = Inches(13.333)   # 16:9
prs.slide_height = Inches(7.5)

SLIDE_W = prs.slide_width
SLIDE_H = prs.slide_height


def add_blank_slide():
    return prs.slides.add_slide(prs.slide_layouts[6])  # blank layout


def add_bg(slide, color=BG):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = color
    bg.line.fill.background()
    return bg


def add_top_bar(slide, height=Inches(0.5)):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, height)
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    return bar


def add_text(slide, text, left, top, width, height, *, size=18, bold=False,
             color=INK, align=PP_ALIGN.LEFT, font="Arial", anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_multitext(slide, lines, left, top, width, height, *, sizes=None,
                  bolds=None, colors=None, aligns=None, spacings=None, font="Arial"):
    """lines: list of strings; sizes/bolds/colors/aligns: per-line lists or None."""
    n = len(lines)
    sizes = sizes or [18] * n
    bolds = bolds or [False] * n
    colors = colors or [INK] * n
    aligns = aligns or [PP_ALIGN.LEFT] * n
    spacings = spacings or [Pt(6)] * n
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = aligns[i]
        p.space_after = spacings[i]
        run = p.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(sizes[i])
        run.font.bold = bolds[i]
        run.font.color.rgb = colors[i]
    return tb


def add_bullets(slide, bullets, left, top, width, height, *, size=16, color=INK,
                bullet_size=20, bullet_color=MIDBLUE, line_spacing=Pt(8)):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    for i, item in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = line_spacing
        bullet_run = p.add_run()
        bullet_run.text = "•  "
        bullet_run.font.name = "Arial"
        bullet_run.font.size = Pt(bullet_size)
        bullet_run.font.color.rgb = bullet_color
        bullet_run.font.bold = True
        text_run = p.add_run()
        text_run.text = item
        text_run.font.name = "Arial"
        text_run.font.size = Pt(size)
        text_run.font.color.rgb = color
    return tb


def add_card(slide, left, top, width, height, *, fill=WHITE, line_color=None):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    if line_color:
        box.line.color.rgb = line_color
        box.line.width = Pt(1)
    else:
        box.line.fill.background()
    return box


def add_slide_header(slide, eyebrow, title):
    add_top_bar(slide)
    add_text(slide, eyebrow, Inches(0.5), Inches(0.65), Inches(12.3), Inches(0.3),
             size=11, bold=True, color=MIDBLUE)
    add_text(slide, title, Inches(0.5), Inches(0.95), Inches(12.3), Inches(0.6),
             size=28, bold=True, color=NAVY)


def add_footer(slide, page_num, total):
    add_text(slide, f"Klai Saif  ·  Semester 1  ·  Diagnostic Framework",
             Inches(0.5), Inches(7.1), Inches(8), Inches(0.3),
             size=9, color=MUTED)
    add_text(slide, f"{page_num} / {total}",
             Inches(12.3), Inches(7.1), Inches(0.8), Inches(0.3),
             size=9, color=MUTED, align=PP_ALIGN.RIGHT)


# =================================================================
# SLIDE 1 — TITLE  (clean, light background)
# =================================================================
s = add_blank_slide()
add_bg(s, WHITE)

# Top accent bar — thin navy strip
top_bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(0.35))
top_bar.fill.solid()
top_bar.fill.fore_color.rgb = NAVY
top_bar.line.fill.background()

# Eyebrow label
add_text(s, "MSc Research Activity  ·  Semester 1",
         Inches(0.5), Inches(0.9), Inches(12.3), Inches(0.4),
         size=14, bold=True, color=MIDBLUE, align=PP_ALIGN.CENTER)

# Main title — clearly separated, ample whitespace
add_text(s, "Diagnostic Analysis of Temporal",
         Inches(0.5), Inches(2.0), Inches(12.3), Inches(0.9),
         size=42, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
add_text(s, "Inconsistency in AnimateDiff",
         Inches(0.5), Inches(2.85), Inches(12.3), Inches(0.9),
         size=42, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

# Decorative accent line (single, prominent)
line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                          Inches(5.5), Inches(4.0),
                          Inches(2.3), Inches(0.06))
line.fill.solid()
line.fill.fore_color.rgb = RGBColor(0x0E, 0xA5, 0xE9)
line.line.fill.background()

# Subtitle
add_text(s, "A Multi-Metric Taxonomy of Failure Modes in Open Video Diffusion",
         Inches(0.5), Inches(4.3), Inches(12.3), Inches(0.5),
         size=16, color=MIDBLUE, align=PP_ALIGN.CENTER)

# Author block — bottom third, clear hierarchy
add_text(s, "Klai Saif",
         Inches(0.5), Inches(5.5), Inches(12.3), Inches(0.55),
         size=24, bold=True, color=INK, align=PP_ALIGN.CENTER)
add_text(s, "Master of Science in Artificial Intelligence",
         Inches(0.5), Inches(6.05), Inches(12.3), Inches(0.4),
         size=14, color=MUTED, align=PP_ALIGN.CENTER)
add_text(s, "Academic Year 2025 – 2026",
         Inches(0.5), Inches(6.4), Inches(12.3), Inches(0.4),
         size=12, color=MUTED, align=PP_ALIGN.CENTER)

# Bottom accent bar — matches top
bot_bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                             0, SLIDE_H - Inches(0.2), SLIDE_W, Inches(0.2))
bot_bar.fill.solid()
bot_bar.fill.fore_color.rgb = NAVY
bot_bar.line.fill.background()

# =================================================================
# SLIDE 2 — THE PROBLEM
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "WHY THIS PROJECT", "Open Video Diffusion Has a Temporal-Consistency Problem")

add_text(s,
    "Closed frontier models (Sora, Kling) produce temporally stable video. The open community "
    "uses AnimateDiff — which still fails systematically: limbs morph, faces shift, extra "
    "objects appear. Before any fix can be proposed, the failures must be measured and "
    "categorised properly.",
    Inches(0.5), Inches(1.8), Inches(12.3), Inches(1.2),
    size=15, color=INK)

# Three pillar cards
cards = [
    ("Evaluation breadth", "A single metric can't capture all failure types. We need pixel, perceptual, semantic, motion, and identity dimensions.", MIDBLUE),
    ("Failure characterisation", "Translating quantitative scores into human-meaningful failure categories with mechanistic mapping.", MIDBLUE),
    ("Metric – human alignment", "When metrics disagree with human judgment, the disagreement itself is information about metric blind spots.", MIDBLUE),
]
y = Inches(3.2)
card_w = Inches(4.0)
gap = Inches(0.15)
x0 = Inches(0.5)
for i, (title, body, color) in enumerate(cards):
    x = x0 + i * (card_w + gap)
    add_card(s, x, y, card_w, Inches(2.7), fill=WHITE, line_color=color)
    # accent strip on top
    strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, card_w, Inches(0.08))
    strip.fill.solid()
    strip.fill.fore_color.rgb = color
    strip.line.fill.background()
    add_text(s, title, x + Inches(0.2), y + Inches(0.25),
             card_w - Inches(0.4), Inches(0.5),
             size=16, bold=True, color=NAVY)
    add_text(s, body, x + Inches(0.2), y + Inches(0.9),
             card_w - Inches(0.4), Inches(1.7),
             size=12.5, color=INK)

# Related work footer note (AnimateZero contrast)
add_card(s, Inches(0.5), Inches(6.2), Inches(12.3), Inches(0.7),
         fill=RGBColor(0xE0, 0xF2, 0xFE), line_color=MIDBLUE)
add_text(s,
    "Concurrent work — AnimateZero [Yu et al. 2023] fixes some of these failures by modifying AnimateDiff's temporal attention. Sem-1 characterises the failures empirically first; Sem-2 then proposes a different repair that requires NO architecture change.",
    Inches(0.7), Inches(6.32), Inches(11.9), Inches(0.5),
    size=11.5, color=INK, anchor=MSO_ANCHOR.MIDDLE)

add_footer(s, 2, 12)


# =================================================================
# SLIDE 3 — METHODOLOGY OVERVIEW
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "METHODOLOGY", "Three-Layer Diagnostic Framework")

add_text(s,
    "Sem-1 delivers Layers 1 and 2. Layer 3 is the intervention work, covered in Sem-2.",
    Inches(0.5), Inches(1.7), Inches(12.3), Inches(0.4),
    size=14, color=MUTED, bold=True)

# Three horizontal layer cards with arrows
layers = [
    ("LAYER 1", "Baseline Quantitative Analysis",
     "39-prompt battery generated with AnimateDiff. 9-metric evaluation pipeline. Per-video JSON outputs and aggregate CSV.",
     MIDBLUE),
    ("LAYER 2", "Failure Mode Taxonomy",
     "Structured manual annotation of representative videos. 6 failure categories with mechanistic mapping. 4 recurring sub-patterns discovered.",
     MIDBLUE),
    ("LAYER 3", "Inference-Time Intervention (Sem 2)",
     "Frame embedding carry-over via IP-Adapter. Paired statistical comparison against the Layer-1 baseline.",
     MUTED),
]

y = Inches(2.5)
card_w = Inches(4.0)
gap = Inches(0.15)
x0 = Inches(0.5)
for i, (eyebrow, title, body, color) in enumerate(layers):
    x = x0 + i * (card_w + gap)
    add_card(s, x, y, card_w, Inches(3.8), fill=WHITE, line_color=color)
    strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, card_w, Inches(0.08))
    strip.fill.solid()
    strip.fill.fore_color.rgb = color
    strip.line.fill.background()
    add_text(s, eyebrow, x + Inches(0.2), y + Inches(0.3),
             card_w - Inches(0.4), Inches(0.3),
             size=11, bold=True, color=color)
    add_text(s, title, x + Inches(0.2), y + Inches(0.7),
             card_w - Inches(0.4), Inches(0.7),
             size=17, bold=True, color=NAVY)
    add_text(s, body, x + Inches(0.2), y + Inches(1.6),
             card_w - Inches(0.4), Inches(2.0),
             size=12.5, color=INK)

add_footer(s, 3, 12)


# =================================================================
# SLIDE 4 — PROMPT BATTERY
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "STAGE 1", "Prompt Battery: 3 × 3 × 2 Factorial Design")

add_text(s,
    "39 prompts in a balanced factorial: every cell of the design has equal representation, "
    "preventing any single category from dominating the aggregate results.",
    Inches(0.5), Inches(1.7), Inches(12.3), Inches(0.6),
    size=14, color=INK)

# Three big stat panels
panels = [
    ("3", "Subject types", "human  ·  animal  ·  scene", MIDBLUE),
    ("3", "Motion types", "static  ·  smooth camera  ·  dynamic action", MIDBLUE),
    ("2", "Complexity levels", "simple  ·  detailed", MIDBLUE),
]
y = Inches(2.7)
panel_w = Inches(4.0)
gap = Inches(0.15)
x0 = Inches(0.5)
for i, (num, label, sub, color) in enumerate(panels):
    x = x0 + i * (panel_w + gap)
    add_card(s, x, y, panel_w, Inches(2.4), fill=NAVY, line_color=NAVY)
    add_text(s, num, x, y + Inches(0.3), panel_w, Inches(1.0),
             size=64, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, label, x, y + Inches(1.4), panel_w, Inches(0.4),
             size=16, bold=True, color=RGBColor(0xBA, 0xE6, 0xFD), align=PP_ALIGN.CENTER)
    add_text(s, sub, x, y + Inches(1.8), panel_w, Inches(0.5),
             size=12, color=RGBColor(0x9C, 0xA3, 0xAF), align=PP_ALIGN.CENTER)

# Bottom bar with totals
add_text(s, "= 36 prompts + 3 pilot prompts = 39 total. Deterministic seeds. Same battery reused in Sem 2.",
         Inches(0.5), Inches(5.6), Inches(12.3), Inches(0.5),
         size=14, color=MIDBLUE, bold=True, align=PP_ALIGN.CENTER)

add_footer(s, 4, 12)


# =================================================================
# SLIDE 5 — 9 METRICS
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "STAGE 2", "9-Metric Evaluation Pipeline")

add_text(s,
    "Started from the 5 metrics specified in the proposal. Added 4 during pilot to close specific gaps.",
    Inches(0.5), Inches(1.7), Inches(12.3), Inches(0.4),
    size=14, color=MUTED)

# Metric family cards
families = [
    ("PIXEL", "SSIM × 2", "consecutive + anchor-to-first", "Captures pixel-structural change.", RGBColor(0x94, 0xA3, 0xB8)),
    ("PERCEPTUAL", "LPIPS × 2", "consecutive + anchor-to-first", "Captures human-perception-aligned drift.", MIDBLUE),
    ("SEMANTIC", "CLIP × 3", "prompt + frame-to-frame + anchor", "Captures meaning-level continuity.", MIDBLUE),
    ("MOTION", "Optical Flow × 1", "Farneback warping error", "Captures motion-smoothness violations.", RGBColor(0xD9, 0x77, 0x06)),
    ("IDENTITY", "ArcFace × 1", "human-subject prompts only", "Captures face-identity drift across frames.", RGBColor(0x16, 0xA3, 0x4A)),
]

y_top = Inches(2.4)
row_h = Inches(0.85)
gap = Inches(0.07)
x_eyebrow = Inches(0.5)
x_metric = Inches(2.4)
x_detail = Inches(5.0)
x_purpose = Inches(8.3)

for i, (eyebrow, metric, detail, purpose, color) in enumerate(families):
    y = y_top + i * (row_h + gap)
    # accent stripe on the left
    stripe = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x_eyebrow, y, Inches(0.1), row_h)
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = color
    stripe.line.fill.background()
    add_text(s, eyebrow, x_eyebrow + Inches(0.2), y + Inches(0.15),
             Inches(2.0), Inches(0.4), size=12, bold=True, color=color)
    add_text(s, metric, x_metric, y + Inches(0.1), Inches(2.5), row_h - Inches(0.2),
             size=18, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, detail, x_detail, y + Inches(0.1), Inches(3.2), row_h - Inches(0.2),
             size=13, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, purpose, x_purpose, y + Inches(0.1), Inches(4.8), row_h - Inches(0.2),
             size=12.5, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)

add_footer(s, 5, 12)


# =================================================================
# SLIDE 6 — FAILURE TAXONOMY
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "STAGE 3", "Six Failure Categories — Empirically Derived")

add_text(s,
    "Five categories from the proposal; two added during annotation; one (Temporal Attention Collapse) not observed. "
    "Each category mapped to the metrics that catch it.",
    Inches(0.5), Inches(1.7), Inches(12.3), Inches(0.6),
    size=13, color=MUTED)

# 6 category cards in a 3x2 grid
categories = [
    ("Structural Deformation", "Limbs / objects change shape impossibly", "8 obs.", RED),
    ("Object / Identity Drift", "Subject features shift across frames", "5 obs.", RED),
    ("Extra Limb / Hallucination", "Phantom objects appear (third hand)", "2 obs.", RED),
    ("Prompt Under-Motion", "Static output despite motion prompt", "2 obs.", AMBER),
    ("Texture Flicker / Artefact", "Local pattern flicker (water circles)", "2 obs.", AMBER),
    ("Metric – Human Disagreement", "Pixel score wrong; CLIP agrees with human", "1 obs.", MIDBLUE),
]

card_w = Inches(4.0)
card_h = Inches(1.55)
gap_x = Inches(0.15)
gap_y = Inches(0.18)
x0 = Inches(0.5)
y0 = Inches(2.6)

for i, (title, body, count, color) in enumerate(categories):
    col = i % 3
    row = i // 3
    x = x0 + col * (card_w + gap_x)
    y = y0 + row * (card_h + gap_y)
    add_card(s, x, y, card_w, card_h, fill=WHITE, line_color=color)
    strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, Inches(0.1), card_h)
    strip.fill.solid()
    strip.fill.fore_color.rgb = color
    strip.line.fill.background()
    add_text(s, title, x + Inches(0.25), y + Inches(0.15),
             card_w - Inches(1.2), Inches(0.4),
             size=14, bold=True, color=NAVY)
    add_text(s, count, x + card_w - Inches(1.0), y + Inches(0.15),
             Inches(0.8), Inches(0.4),
             size=12, bold=True, color=color, align=PP_ALIGN.RIGHT)
    add_text(s, body, x + Inches(0.25), y + Inches(0.65),
             card_w - Inches(0.4), card_h - Inches(0.7),
             size=12, color=INK)

# Plus sub-patterns line
add_text(s, "+ 4 recurring sub-patterns:  leg↔tail confusion  ·  material/fluid drift  ·  anatomical micro-failures  ·  zoom inflation",
         Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.4),
         size=12, color=MIDBLUE, bold=True, align=PP_ALIGN.CENTER)

add_footer(s, 6, 12)


# =================================================================
# SLIDE 7 — KEY FINDING 1: METRIC OVER-PENALISATION
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "KEY FINDING #1", "Metrics Over-Penalise Smooth Camera Motion")

# Left panel — the case
add_card(s, Inches(0.5), Inches(1.8), Inches(6.0), Inches(5.0),
         fill=WHITE, line_color=RGBColor(0xCB, 0xD5, 0xE1))
add_text(s, "Case: scene_smooth_simple_002", Inches(0.7), Inches(2.0),
         Inches(5.6), Inches(0.4), size=14, bold=True, color=NAVY)
add_text(s, '"A slow camera pan across a mountain landscape"',
         Inches(0.7), Inches(2.4), Inches(5.6), Inches(0.4),
         size=12, color=MUTED)

add_multitext(s,
    ["Worst SSIM-anchor in dataset:  0.181",
     "Worst flow error in dataset:    28.8",
     "Worst LPIPS-anchor in dataset:  0.470",
     "",
     "BUT  CLIP-anchor:               0.981 ✓",
     "",
     "Human judgment: no visible failure."],
    Inches(0.7), Inches(3.0), Inches(5.6), Inches(3.5),
    sizes=[14, 14, 14, 8, 14, 8, 14],
    bolds=[True, True, True, False, True, False, True],
    colors=[RED, RED, RED, INK, GREEN, INK, MIDBLUE],
    spacings=[Pt(6)]*7)

# Right panel — explanation
add_text(s, "Why it happens", Inches(7.0), Inches(1.9),
         Inches(5.8), Inches(0.4), size=16, bold=True, color=NAVY)

add_multitext(s,
    ["SSIM and LPIPS compare images at fixed spatial positions.",
     "A global pan = every pixel moves = maximum score change at every position.",
     "Farneback flow degrades on large uniform global motion fields.",
     "CLIP works in a roughly translation-invariant semantic space — it sees the same mountain.",
     "",
     "Methodology implication:",
     "Always report CLIP-anchor alongside pixel/flow metrics on smooth-camera prompts. The CLIP anchor is the sanity check that pixel metrics are not over-penalising legitimate camera motion."],
    Inches(7.0), Inches(2.4), Inches(5.8), Inches(4.5),
    sizes=[13, 13, 13, 13, 8, 14, 13],
    bolds=[False, False, False, False, False, True, False],
    colors=[INK, INK, INK, INK, INK, MIDBLUE, INK],
    spacings=[Pt(8)]*7)

add_footer(s, 7, 12)


# =================================================================
# SLIDE 8 — KEY FINDING 2: ARCFACE CATCHES WHAT PIXEL MISSES
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "KEY FINDING #2", "ArcFace Catches Failures the Pixel Metrics Miss")

# Left panel — the case
add_card(s, Inches(0.5), Inches(1.8), Inches(6.0), Inches(5.0),
         fill=WHITE, line_color=RGBColor(0xCB, 0xD5, 0xE1))
add_text(s, "Case: human_dynamic_simple_001", Inches(0.7), Inches(2.0),
         Inches(5.6), Inches(0.4), size=14, bold=True, color=NAVY)
add_text(s, '"A basketball player performing a slam dunk"',
         Inches(0.7), Inches(2.4), Inches(5.6), Inches(0.4),
         size=12, color=MUTED)
add_text(s, "Visible failures: third hand + duplicate basketball + blurred face",
         Inches(0.7), Inches(2.7), Inches(5.6), Inches(0.4),
         size=11, color=MUTED, anchor=MSO_ANCHOR.TOP)

add_multitext(s,
    ["SSIM-anchor:  0.858  (looks stable)",
     "LPIPS-anchor: 0.130  (looks stable)",
     "Flow error:   5.11   (looks stable)",
     "",
     "BUT  ArcFace identity: 0.250 ⚠",
     "      Detection rate:  6/16 frames ⚠",
     "",
     "Identity metric catches what pixel metrics smooth over."],
    Inches(0.7), Inches(3.2), Inches(5.6), Inches(3.5),
    sizes=[14, 14, 14, 8, 14, 14, 8, 13],
    bolds=[True, True, True, False, True, True, False, True],
    colors=[MUTED, MUTED, MUTED, INK, RED, RED, INK, MIDBLUE],
    spacings=[Pt(6)]*8)

# Right panel — explanation
add_text(s, "Why pixel metrics miss it", Inches(7.0), Inches(1.9),
         Inches(5.8), Inches(0.4), size=16, bold=True, color=NAVY)

add_multitext(s,
    ["SSIM and LPIPS aggregate over the whole frame.",
     "The third hand is a small region; it averages with the much larger correct region.",
     "Score remains middling — failure invisible.",
     "ArcFace looks at the face only, which is also spatially small but is the ONLY thing it looks at.",
     "Face degradation produces a large embedding shift even when the rest of the frame is fine.",
     "",
     "Methodology implication:",
     "For human-subject prompts, always report ArcFace alongside pixel/flow. Also report ArcFace detection rate — failure to detect a face is itself a quality signal (3 of 13 human videos failed detection, all matching visual quality failures)."],
    Inches(7.0), Inches(2.4), Inches(5.8), Inches(4.6),
    sizes=[12.5, 12.5, 12.5, 12.5, 12.5, 8, 13, 12.5],
    bolds=[False]*5 + [False, True, False],
    colors=[INK]*5 + [INK, MIDBLUE, INK],
    spacings=[Pt(6)]*8)

add_footer(s, 8, 12)


# =================================================================
# SLIDE 9 — SUB-PATTERNS
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "DISCUSSION", "Four Recurring Sub-Patterns Discovered During Annotation")

subs = [
    ("Leg ↔ Tail Confusion",
     "Animal back legs morph into the tail.",
     "Observed independently on a bird and a horse. Suggests an architectural failure (no stable concept of leg-vs-tail attachment), not a one-off case.",
     RGBColor(0xF9, 0x73, 0x16)),
    ("Material / Fluid Drift",
     "Liquid changes identity mid-pour.",
     "Coffee transforms into clear water-like liquid in mid-air while the source cup still shows coffee. Distinct from geometric failures.",
     RGBColor(0x06, 0xB6, 0xD4)),
    ("Anatomical Micro-Failures",
     "Small articulated structures fail.",
     "Missing fingers, morphing beaks, instrument keys. The metric suite is BLIND to these because the affected region is too small.",
     RED),
    ("Zoom-Inflation",
     "Camera zoom inflates LPIPS and ArcFace.",
     "Both metrics interpret zoom-in as identity change. Critical methodological caveat for any future evaluation under zoom prompts.",
     RGBColor(0x8B, 0x5C, 0xF6)),
]

card_w = Inches(6.1)
card_h = Inches(2.2)
gap = Inches(0.2)
x0 = Inches(0.5)
y0 = Inches(2.0)

for i, (title, summary, body, color) in enumerate(subs):
    col = i % 2
    row = i // 2
    x = x0 + col * (card_w + gap)
    y = y0 + row * (card_h + gap)
    add_card(s, x, y, card_w, card_h, fill=WHITE, line_color=color)
    strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, card_w, Inches(0.08))
    strip.fill.solid()
    strip.fill.fore_color.rgb = color
    strip.line.fill.background()
    add_text(s, title, x + Inches(0.25), y + Inches(0.2),
             card_w - Inches(0.4), Inches(0.4),
             size=16, bold=True, color=NAVY)
    add_text(s, summary, x + Inches(0.25), y + Inches(0.7),
             card_w - Inches(0.4), Inches(0.4),
             size=13, color=color, bold=True)
    add_text(s, body, x + Inches(0.25), y + Inches(1.15),
             card_w - Inches(0.4), card_h - Inches(1.2),
             size=12, color=INK)

add_footer(s, 9, 12)


# =================================================================
# SLIDE 10 — RESULTS SUMMARY BY MOTION TYPE
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "RESULTS", "Aggregate Patterns by Motion Category")

# Headline statement
add_text(s, "Smooth-camera motion is the most unstable category on every pixel/perceptual metric — but CLIP-anchor stays high, confirming the disagreement is metric-driven, not content-driven.",
         Inches(0.5), Inches(1.7), Inches(12.3), Inches(0.8),
         size=14, color=INK)

# Comparison table-like cards
add_text(s, "Mean per metric, by motion type:", Inches(0.5), Inches(2.6),
         Inches(12.3), Inches(0.3), size=12, bold=True, color=MUTED)

# Header
header_y = Inches(3.0)
col_x = [Inches(0.5), Inches(3.5), Inches(5.5), Inches(7.5), Inches(9.5), Inches(11.5)]
col_w = [Inches(3.0), Inches(2.0), Inches(2.0), Inches(2.0), Inches(2.0), Inches(1.5)]
header_labels = ["Motion type", "SSIM-anchor", "LPIPS-anchor", "CLIP-anchor", "Flow error", ""]
for x, w, lbl in zip(col_x, col_w, header_labels):
    add_text(s, lbl, x, header_y, w, Inches(0.4),
             size=12, bold=True, color=WHITE if lbl else INK)
header_bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4), header_y,
                                Inches(12.5), Inches(0.4))
header_bar.fill.solid()
header_bar.fill.fore_color.rgb = NAVY
header_bar.line.fill.background()
# Re-add header text on top
for x, w, lbl in zip(col_x, col_w, header_labels):
    add_text(s, lbl, x + Inches(0.1), header_y + Inches(0.05),
             w, Inches(0.3), size=12, bold=True, color=WHITE)

rows = [
    ("Static",          "0.818", "0.168", "0.981", "5.44",  GREEN),
    ("Dynamic action",  "0.738", "0.215", "0.972", "7.77",  AMBER),
    ("Smooth camera",   "0.552", "0.321", "0.969", "12.15", RED),
]
row_y = header_y + Inches(0.5)
row_h = Inches(0.55)
for i, (label, ssim, lpips, clip, flow, color) in enumerate(rows):
    y = row_y + i * row_h
    if i % 2 == 0:
        row_bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4), y, Inches(12.5), row_h)
        row_bg.fill.solid()
        row_bg.fill.fore_color.rgb = RGBColor(0xEB, 0xF1, 0xF8)
        row_bg.line.fill.background()
    add_text(s, label, col_x[0] + Inches(0.1), y + Inches(0.12),
             col_w[0], Inches(0.3), size=13, bold=True, color=INK)
    add_text(s, ssim, col_x[1] + Inches(0.1), y + Inches(0.12),
             col_w[1], Inches(0.3), size=13, color=color)
    add_text(s, lpips, col_x[2] + Inches(0.1), y + Inches(0.12),
             col_w[2], Inches(0.3), size=13, color=color)
    add_text(s, clip, col_x[3] + Inches(0.1), y + Inches(0.12),
             col_w[3], Inches(0.3), size=13, color=MIDBLUE if i == 2 else INK,
             bold=(i == 2))
    add_text(s, flow, col_x[4] + Inches(0.1), y + Inches(0.12),
             col_w[4], Inches(0.3), size=13, color=color)

# Bottom callout
add_text(s,
    "Notice: smooth camera is worst on every pixel/flow metric (red) but CLIP-anchor barely changes (0.972 → 0.969 → 0.981). Semantic content stays stable; pixel scores are misleading.",
    Inches(0.5), Inches(6.2), Inches(12.3), Inches(0.8),
    size=13, color=MIDBLUE, bold=True)

add_footer(s, 10, 12)


# =================================================================
# SLIDE 11 — DELIVERABLES
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "DELIVERABLES", "What Sem-1 Produces, Ready for Sem-2")

deliverables = [
    "39-prompt battery CSV (fully reproducible with fixed seeds)",
    "9-metric evaluation pipeline (Python, ~700 LOC, version-pinned)",
    "Per-video metric JSONs (39 files) + aggregate CSV",
    "6-category taxonomy + 4 sub-patterns documentation",
    "24 structured manual annotation rows across 13 videos",
    "Worst-N rankings + analysis figures",
    "Resolved metric–human disagreement framework",
    "Semester-1 report (~10,400 words, 40 pages)",
    "HTML demo + supporting documents",
]

add_text(s,
    "Everything is delivered as reusable code, raw data, and structured documentation. "
    "Sem-2 inherits this work as inputs to a clearly-defined paired-comparison pipeline.",
    Inches(0.5), Inches(1.7), Inches(12.3), Inches(0.8),
    size=13, color=MUTED)

add_bullets(s, deliverables, Inches(0.7), Inches(2.7), Inches(12.0), Inches(4.0),
            size=14, bullet_size=16, bullet_color=GREEN, line_spacing=Pt(8))

# Hand-off banner
banner = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                            Inches(0.5), Inches(6.4), Inches(12.3), Inches(0.6))
banner.fill.solid()
banner.fill.fore_color.rgb = MIDBLUE
banner.line.fill.background()
add_text(s, "Sem-2 inherits: same prompt battery + same metric pipeline → guarantees the carry-over comparison is paired and identical-metric.",
         Inches(0.7), Inches(6.5), Inches(11.9), Inches(0.4),
         size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

add_footer(s, 11, 12)


# =================================================================
# SLIDE 12 — CLOSING
# =================================================================
s = add_blank_slide()
add_bg(s, NAVY)

# Decorative top line
line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(1.0),
                          Inches(2.3), Inches(0.04))
line.fill.solid()
line.fill.fore_color.rgb = RGBColor(0x0E, 0xA5, 0xE9)
line.line.fill.background()

add_text(s, "Summary", Inches(0.5), Inches(1.4), Inches(12.3), Inches(0.6),
         size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# Three pillars
pillars = [
    ("9 metrics",
     "Pixel · perceptual · semantic · motion · identity",
     "Three added beyond the original proposal."),
    ("6 categories + 4 sub-patterns",
     "Failure modes mapped to specific metric signatures",
     "Two categories added empirically."),
    ("Methodology contribution",
     "Resolved 2 classes of metric–human disagreement",
     "And documented 3 metric blind spots."),
]
y = Inches(2.8)
card_w = Inches(4.0)
gap = Inches(0.15)
x0 = Inches(0.5)
for i, (heading, sub, note) in enumerate(pillars):
    x = x0 + i * (card_w + gap)
    add_card(s, x, y, card_w, Inches(2.5),
             fill=RGBColor(0x24, 0x35, 0x59), line_color=None)
    add_text(s, heading, x, y + Inches(0.4), card_w, Inches(0.6),
             size=22, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, sub, x + Inches(0.3), y + Inches(1.2),
             card_w - Inches(0.6), Inches(0.6),
             size=12, color=RGBColor(0xBA, 0xE6, 0xFD), align=PP_ALIGN.CENTER)
    add_text(s, note, x + Inches(0.3), y + Inches(1.8),
             card_w - Inches(0.6), Inches(0.6),
             size=11, color=RGBColor(0x9C, 0xA3, 0xAF), align=PP_ALIGN.CENTER,
             font="Arial")

# Footer signature
add_text(s, "Sem-2 will use this diagnostic framework to evaluate an inference-time intervention.",
         Inches(0.5), Inches(5.8), Inches(12.3), Inches(0.4),
         size=14, color=RGBColor(0x7D, 0xD3, 0xFC), align=PP_ALIGN.CENTER)
add_text(s, "Thank you  ·  Questions?",
         Inches(0.5), Inches(6.5), Inches(12.3), Inches(0.6),
         size=24, bold=True, color=WHITE, align=PP_ALIGN.CENTER)


# =================================================================
prs.save(OUT)
print(f"Wrote {OUT}")
print(f"Slides: {len(prs.slides)}")
print(f"Size: {OUT.stat().st_size / 1024:.1f} KB")
