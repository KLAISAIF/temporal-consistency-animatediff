"""Generate the Semester-2 presentation (≤ 8 minutes).

Slide deck = 13 slides, ~35-40 seconds each = ~8 minutes total.
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUT = Path(__file__).resolve().parents[1] / "reports" / "semester2_presentation.pptx"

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
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

SLIDE_W = prs.slide_width
SLIDE_H = prs.slide_height


def add_blank_slide():
    return prs.slides.add_slide(prs.slide_layouts[6])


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
    n = len(lines)
    sizes = sizes or [18] * n
    bolds = bolds or [False] * n
    colors = colors or [INK] * n
    aligns = aligns or [PP_ALIGN.LEFT] * n
    spacings = spacings or [Pt(6)] * n
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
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
    add_text(slide, "Klai Saif  ·  Semester 2  ·  Inference-Time Intervention",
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

# Top accent bar
top_bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(0.35))
top_bar.fill.solid()
top_bar.fill.fore_color.rgb = NAVY
top_bar.line.fill.background()

# Eyebrow label
add_text(s, "MSc Research Activity  ·  Semester 2",
         Inches(0.5), Inches(0.85), Inches(12.3), Inches(0.4),
         size=14, bold=True, color=MIDBLUE, align=PP_ALIGN.CENTER)

# Main title
add_text(s, "Inference-Time Repair of",
         Inches(0.5), Inches(1.85), Inches(12.3), Inches(0.9),
         size=40, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
add_text(s, "Temporal Inconsistency in AnimateDiff",
         Inches(0.5), Inches(2.65), Inches(12.3), Inches(0.9),
         size=40, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

# Decorative accent line
line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                          Inches(5.5), Inches(3.85),
                          Inches(2.3), Inches(0.06))
line.fill.solid()
line.fill.fore_color.rgb = RGBColor(0x0E, 0xA5, 0xE9)
line.line.fill.background()

# Subtitle
add_text(s, "IP-Adapter Carry-Over + Four Pre-Registered Robustness Extensions",
         Inches(0.5), Inches(4.15), Inches(12.3), Inches(0.5),
         size=16, color=MIDBLUE, align=PP_ALIGN.CENTER)

# Author block
add_text(s, "Klai Saif",
         Inches(0.5), Inches(5.0), Inches(12.3), Inches(0.55),
         size=24, bold=True, color=INK, align=PP_ALIGN.CENTER)
add_text(s, "Master of Science in Artificial Intelligence",
         Inches(0.5), Inches(5.55), Inches(12.3), Inches(0.4),
         size=14, color=MUTED, align=PP_ALIGN.CENTER)
add_text(s, "Academic Year 2025 – 2026",
         Inches(0.5), Inches(5.9), Inches(12.3), Inches(0.4),
         size=12, color=MUTED, align=PP_ALIGN.CENTER)

# Result-preview card — sits above the bottom bar
add_card(s, Inches(2.5), Inches(6.5), Inches(8.3), Inches(0.55),
         fill=RGBColor(0xDC, 0xFC, 0xE7), line_color=GREEN)
add_text(s, "Result preview:   LPIPS  -36 %   ·   ArcFace  +24 %   ·   RAFT flow  -46 %",
         Inches(2.5), Inches(6.55), Inches(8.3), Inches(0.45),
         size=13, bold=True, color=GREEN, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)

# Bottom accent bar — matches top
bot_bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                             0, SLIDE_H - Inches(0.2), SLIDE_W, Inches(0.2))
bot_bar.fill.solid()
bot_bar.fill.fore_color.rgb = NAVY
bot_bar.line.fill.background()


# =================================================================
# SLIDE 2 — RECAP + QUESTION
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "BUILDING ON SEM 1", "From Diagnosis to Intervention")

# Two columns
add_text(s, "Sem 1 told us...", Inches(0.5), Inches(1.8),
         Inches(6.0), Inches(0.4), size=18, bold=True, color=NAVY)
add_multitext(s,
    ["AnimateDiff fails in CHARACTERISABLE ways.",
     "Failures are predictable from prompt category.",
     "Some failure modes are caught by some metrics; others have documented blind spots.",
     "We have a sharp 9-metric diagnostic framework that can detect whether any intervention actually fixes anything."],
    Inches(0.5), Inches(2.4), Inches(6.0), Inches(4.0),
    sizes=[13]*4, bolds=[False]*4, colors=[INK]*4, spacings=[Pt(10)]*4)

# Vertical divider
div = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.7), Inches(1.8),
                         Inches(0.03), Inches(4.0))
div.fill.solid()
div.fill.fore_color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
div.line.fill.background()

add_text(s, "Sem 2 asks...", Inches(7.0), Inches(1.8),
         Inches(6.0), Inches(0.4), size=18, bold=True, color=NAVY)

# Big question
add_text(s, "Can we fix the failures",
         Inches(7.0), Inches(2.5), Inches(6.0), Inches(0.6),
         size=22, bold=True, color=MIDBLUE)
add_text(s, "without retraining anything?",
         Inches(7.0), Inches(3.1), Inches(6.0), Inches(0.6),
         size=22, bold=True, color=MIDBLUE)

add_multitext(s,
    ["Specifically: an inference-time mechanism that:",
     "    – does not modify the AnimateDiff weights",
     "    – does not modify the motion module",
     "    – uses only pre-trained components",
     "    – is validated by paired statistical tests"],
    Inches(7.0), Inches(4.1), Inches(6.0), Inches(2.5),
    sizes=[13, 12.5, 12.5, 12.5, 12.5], bolds=[True, False, False, False, False],
    colors=[INK]*5, spacings=[Pt(6)]*5)

add_footer(s, 2, 14)


# =================================================================
# SLIDE 3 — THE MECHANISM
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "THE INTERVENTION", "IP-Adapter Carry-Over: Frame 0 as Visual Anchor")

# Pipeline diagram (text-based)
add_text(s, "Mechanism", Inches(0.5), Inches(1.8),
         Inches(12.3), Inches(0.4), size=15, bold=True, color=NAVY)

# Pipeline boxes
pipe_y = Inches(2.4)
boxes = [
    ("Baseline\nVideo", "Sem-1 output", MIDBLUE),
    ("Frame 0", "Extracted as PNG", MIDBLUE),
    ("IP-Adapter\nImage Encoder", "CLIP-ViT-H\n→ embedding", MIDBLUE),
    ("Cross-Attention\nInjection", "All 16 frames\nconditioned", NAVY),
    ("Carry-over\nVideo", "Same prompt,\nsame seed", GREEN),
]
box_w = Inches(2.2)
gap = Inches(0.2)
x0 = Inches(0.5)
for i, (label, sub, color) in enumerate(boxes):
    x = x0 + i * (box_w + gap)
    add_card(s, x, pipe_y, box_w, Inches(1.5), fill=WHITE, line_color=color)
    # color strip top
    strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, pipe_y, box_w, Inches(0.08))
    strip.fill.solid()
    strip.fill.fore_color.rgb = color
    strip.line.fill.background()
    add_text(s, label, x, pipe_y + Inches(0.25),
             box_w, Inches(0.7),
             size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_text(s, sub, x, pipe_y + Inches(0.95),
             box_w, Inches(0.5),
             size=10, color=MUTED, align=PP_ALIGN.CENTER)
    # arrow between boxes
    if i < len(boxes) - 1:
        arrow_x = x + box_w + Inches(0.03)
        arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, arrow_x, pipe_y + Inches(0.65),
                                   Inches(0.15), Inches(0.2))
        arrow.fill.solid()
        arrow.fill.fore_color.rgb = MIDBLUE
        arrow.line.fill.background()

# Key properties below
add_text(s, "Key properties", Inches(0.5), Inches(4.4),
         Inches(12.3), Inches(0.4), size=15, bold=True, color=NAVY)
props = [
    "NO retraining of AnimateDiff, the motion adapter, the VAE, or the text encoder.",
    "NO fine-tuning of any IP-Adapter weights — loaded pre-trained from h94/IP-Adapter.",
    "λ ∈ [0, 1] controls carry-over strength (gate on the image-attention contribution).",
    "Paired comparison: every carry-over video uses the same prompt + seed as its baseline twin.",
]
add_bullets(s, props, Inches(0.7), Inches(5.0),
            Inches(12.0), Inches(2.0),
            size=13, bullet_size=14, bullet_color=GREEN, line_spacing=Pt(6))

add_footer(s, 3, 14)


# =================================================================
# SLIDE 4 — THE DEVIATION (defense)
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "DEVIATION FROM PROPOSAL", "Adapting Autoregressive Carry-Over to AnimateDiff")

# Two columns
add_text(s, "Proposal text",
         Inches(0.5), Inches(1.8), Inches(6.0), Inches(0.4),
         size=15, bold=True, color=NAVY)
add_card(s, Inches(0.5), Inches(2.3), Inches(6.0), Inches(1.4),
         fill=RGBColor(0xFE, 0xF3, 0xC7), line_color=AMBER)
add_text(s,
    '"DINO or CLIP features extracted from frame t are injected as an additional conditioning signal when generating frame t+1"',
    Inches(0.7), Inches(2.5), Inches(5.6), Inches(1.0),
    size=12, color=INK)

# Problem
add_text(s, "Problem", Inches(0.5), Inches(4.0),
         Inches(6.0), Inches(0.4), size=15, bold=True, color=RED)
add_multitext(s,
    ["AnimateDiff is NOT autoregressive.",
     "All 16 frames are produced by one parallel U-Net forward pass.",
     "There is no point in the generation loop at which frame t exists but frame t+1 does not.",
     "The proposal's literal mechanism is not implementable on this architecture."],
    Inches(0.5), Inches(4.5), Inches(6.0), Inches(2.5),
    sizes=[13]*4, bolds=[True, False, False, False], colors=[INK]*4,
    spacings=[Pt(6)]*4)

# Right column — adaptation
add_text(s, "Adaptation", Inches(7.0), Inches(1.8),
         Inches(6.0), Inches(0.4), size=15, bold=True, color=NAVY)
add_card(s, Inches(7.0), Inches(2.3), Inches(6.0), Inches(1.4),
         fill=RGBColor(0xDC, 0xFC, 0xE7), line_color=GREEN)
add_text(s,
    "IP-Adapter is the closest off-the-shelf equivalent of the proposal's intent on AnimateDiff: same goal (soft visual memory), AnimateDiff-compatible mechanism.",
    Inches(7.2), Inches(2.5), Inches(5.6), Inches(1.0),
    size=12, color=INK)

add_text(s, "Why it is faithful", Inches(7.0), Inches(4.0),
         Inches(6.0), Inches(0.4), size=15, bold=True, color=GREEN)
add_multitext(s,
    ["Proposal's intent: soft temporal memory, no retraining.",
     "Achieved: frame-0 features bias all 16 frames via IP-Adapter cross-attention.",
     "Strict generalisation: rather than only frame t informing t+1, frame 0 informs ALL frames.",
     "Empirically validated: success criterion exceeded on both pre-registered primary endpoints."],
    Inches(7.0), Inches(4.5), Inches(6.0), Inches(2.5),
    sizes=[13]*4, bolds=[True, False, False, False], colors=[INK]*4,
    spacings=[Pt(6)]*4)

add_footer(s, 4, 14)


# =================================================================
# SLIDE 5 — COMPARISON TO ANIMATEZERO
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "POSITION IN THE LITERATURE",
                 "Comparison to AnimateZero — Same Problem, Opposite Philosophy")

add_text(s,
    "AnimateZero [Yu et al. 2023] is the closest prior work. Same failure modes targeted (first-frame drift, structural inconsistency under motion). Opposite implementation path.",
    Inches(0.5), Inches(1.75), Inches(12.3), Inches(0.7),
    size=13, color=INK)

# Two-column comparison table
header_y = Inches(2.7)
add_card(s, Inches(0.5), header_y, Inches(6.1), Inches(4.0),
         fill=WHITE, line_color=RGBColor(0xF9, 0x73, 0x16))
strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), header_y,
                           Inches(6.1), Inches(0.5))
strip.fill.solid()
strip.fill.fore_color.rgb = RGBColor(0xF9, 0x73, 0x16)
strip.line.fill.background()
add_text(s, "AnimateZero", Inches(0.5), header_y + Inches(0.08),
         Inches(6.1), Inches(0.4),
         size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_multitext(s,
    ["Modifies AnimateDiff's temporal attention module:",
     "      decoupled into spatial appearance + temporal motion",
     "      replaced with positional-corrected window attention",
     "Requires architecture surgery on the motion adapter.",
     "Intended for: animating still images.",
     "Outcome: stronger mechanistic control over the first-frame bias."],
    Inches(0.7), header_y + Inches(0.7),
    Inches(5.7), Inches(3.2),
    sizes=[13, 11.5, 11.5, 13, 13, 13],
    bolds=[True, False, False, False, False, True],
    colors=[INK, MUTED, MUTED, INK, INK, NAVY],
    spacings=[Pt(5), Pt(3), Pt(8), Pt(8), Pt(8), Pt(8)])

# Our column
add_card(s, Inches(6.75), header_y, Inches(6.1), Inches(4.0),
         fill=WHITE, line_color=GREEN)
strip2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.75), header_y,
                            Inches(6.1), Inches(0.5))
strip2.fill.solid()
strip2.fill.fore_color.rgb = GREEN
strip2.line.fill.background()
add_text(s, "This work  (Sem-2 carry-over)",
         Inches(6.75), header_y + Inches(0.08),
         Inches(6.1), Inches(0.4),
         size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_multitext(s,
    ["Loads IP-Adapter as an EXTERNAL plug-in:",
     "      cross-attention added in parallel to text",
     "      lambda dial controls strength of image contribution",
     "AnimateDiff weights remain entirely untouched.",
     "Intended for: text-to-video temporal-consistency repair.",
     "Outcome: strictly inference-time. Satisfies the proposal's 'no retraining' requirement."],
    Inches(6.95), header_y + Inches(0.7),
    Inches(5.7), Inches(3.2),
    sizes=[13, 11.5, 11.5, 13, 13, 13],
    bolds=[True, False, False, False, False, True],
    colors=[INK, MUTED, MUTED, INK, INK, GREEN],
    spacings=[Pt(5), Pt(3), Pt(8), Pt(8), Pt(8), Pt(8)])

add_footer(s, 5, 14)


# =================================================================
# SLIDE 6 — THE MAIN RESULT
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "MAIN RESULT  (LAYER 3)", "Both Pre-Registered Primary Endpoints Holm-Significant")

# Stat panels
panels = [
    ("LPIPS\nanchor-to-first", "−28 %", "Δ = −0.065 ·  p = 1.2×10⁻⁵", "Holm ✓"),
    ("ArcFace\nidentity", "+17 %", "Δ = +0.096  ·  p = 8.6×10⁻³", "Holm ✓"),
    ("Optical flow\n(Farneback)", "−44 %", "Δ = −3.76  ·  p = 3.4×10⁻⁶", "Holm ✓"),
    ("Metrics improved\noverall", "7 / 9", "Significant under Holm-Bonferroni", "α = 0.05"),
]
y = Inches(2.0)
panel_w = Inches(3.0)
gap = Inches(0.18)
x0 = Inches(0.55)
for i, (label, value, sub, holm) in enumerate(panels):
    x = x0 + i * (panel_w + gap)
    add_card(s, x, y, panel_w, Inches(2.6), fill=NAVY)
    add_text(s, value, x, y + Inches(0.2), panel_w, Inches(1.1),
             size=44, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, label, x + Inches(0.1), y + Inches(1.35),
             panel_w - Inches(0.2), Inches(0.6),
             size=12, bold=True, color=RGBColor(0xBA, 0xE6, 0xFD), align=PP_ALIGN.CENTER)
    add_text(s, sub, x + Inches(0.1), y + Inches(1.95),
             panel_w - Inches(0.2), Inches(0.35),
             size=10, color=RGBColor(0x9C, 0xA3, 0xAF), align=PP_ALIGN.CENTER)
    add_text(s, holm, x + Inches(0.1), y + Inches(2.25),
             panel_w - Inches(0.2), Inches(0.3),
             size=11, bold=True, color=GREEN, align=PP_ALIGN.CENTER)

# Test details below
add_text(s, "Experimental design", Inches(0.5), Inches(5.0),
         Inches(12.3), Inches(0.4), size=15, bold=True, color=NAVY)
add_multitext(s,
    ["Paired t-test + paired Wilcoxon signed-rank, N = 39 prompts × 2 lambdas = 78 paired comparisons.",
     "Family-wise α = 0.05 controlled via Holm-Bonferroni step-down across all 9 metrics.",
     "Pre-specified primary endpoints (LPIPS-anchor + ArcFace) selected BEFORE running the experiment.",
     "Only one metric trends in the wrong direction:  CLIP-prompt similarity −1.4 % (NOT significant — expected IP-Adapter trade-off)."],
    Inches(0.5), Inches(5.5), Inches(12.3), Inches(1.5),
    sizes=[13]*4, bolds=[False]*4, colors=[INK]*4, spacings=[Pt(5)]*4)

add_footer(s, 6, 14)


# =================================================================
# SLIDE 6 — E1: RAFT
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "EXTENSION E1", "RAFT vs Farneback — Estimator Robustness")

# Two-column layout
add_text(s, "Pre-registered hypothesis", Inches(0.5), Inches(1.8),
         Inches(6.0), Inches(0.4), size=14, bold=True, color=NAVY)
add_text(s,
    "RAFT and Farneback rank videos similarly. The Layer-3 carry-over flow improvement holds under either estimator.",
    Inches(0.5), Inches(2.3), Inches(6.0), Inches(1.5),
    size=12, color=INK)

add_text(s, "Result", Inches(0.5), Inches(4.0),
         Inches(6.0), Inches(0.4), size=14, bold=True, color=NAVY)
add_multitext(s,
    ["Spearman ρ(Farneback, RAFT) on baselines:  0.982",
     "(p = 1.8×10⁻²⁸)",
     "",
     "Carry-over RAFT flow:  8.18 → 4.41  (−46 %)",
     "Paired t-test p = 3.4×10⁻⁶",
     "Paired Wilcoxon p = 3.3×10⁻⁹"],
    Inches(0.5), Inches(4.5), Inches(6.0), Inches(2.5),
    sizes=[14, 11, 8, 14, 11, 11], bolds=[True, False, False, True, False, False],
    colors=[INK, MUTED, INK, GREEN, MUTED, MUTED], spacings=[Pt(4)]*6)

# Right — verdict card
add_card(s, Inches(7.0), Inches(1.8), Inches(6.0), Inches(5.0),
         fill=RGBColor(0xDC, 0xFC, 0xE7), line_color=GREEN)
add_text(s, "VERDICT", Inches(7.2), Inches(2.0),
         Inches(5.6), Inches(0.4), size=14, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text(s, "✓  WIN", Inches(7.2), Inches(2.5),
         Inches(5.6), Inches(1.0), size=54, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text(s, "Layer-3 conclusion robust to flow estimator.",
         Inches(7.2), Inches(3.8), Inches(5.6), Inches(0.4),
         size=14, bold=True, color=INK, align=PP_ALIGN.CENTER)
add_text(s,
    "The original RAFT specification in the proposal is satisfied. "
    "The Sem-1 Farneback proxy was not artificially inflating the effect. "
    "RAFT becomes the headline flow metric; Farneback retained as cross-check.",
    Inches(7.2), Inches(4.5), Inches(5.6), Inches(2.0),
    size=12, color=INK)

add_footer(s, 7, 14)


# =================================================================
# SLIDE 7 — E2: LAMBDA SWEEP
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "EXTENSION E2", "Lambda Sweep — Dose-Response Curve")

add_text(s, "Tested lambda ∈ {0.2, 0.3, 0.5, 0.7}.  All three primary metrics improve MONOTONICALLY across the range.",
         Inches(0.5), Inches(1.8), Inches(12.3), Inches(0.4),
         size=14, color=INK)

# Table of results
header_y = Inches(2.4)
col_x = [Inches(0.5), Inches(2.5), Inches(5.0), Inches(8.0), Inches(11.0)]
col_w = [Inches(2.0), Inches(2.5), Inches(3.0), Inches(3.0), Inches(2.0)]
header_labels = ["Lambda", "Δ LPIPS-anchor", "Δ ArcFace identity", "Δ Flow error", "n"]
header_bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4), header_y,
                                Inches(12.5), Inches(0.4))
header_bar.fill.solid()
header_bar.fill.fore_color.rgb = NAVY
header_bar.line.fill.background()
for x, w, lbl in zip(col_x, col_w, header_labels):
    add_text(s, lbl, x + Inches(0.1), header_y + Inches(0.05),
             w, Inches(0.3), size=12, bold=True, color=WHITE)

rows = [
    ("0.2",          "−0.030", "+0.042", "−2.08", "39", INK),
    ("0.3",          "−0.046", "+0.064", "−2.96", "39", INK),
    ("0.5 (initial)", "−0.065", "+0.096", "−3.76", "39", INK),
    ("0.7 (LOCKED)", "−0.084", "+0.136", "−4.48", "39", GREEN),
]
row_y = header_y + Inches(0.5)
row_h = Inches(0.55)
for i, (lam, lpips, arc, flow, n, color) in enumerate(rows):
    y = row_y + i * row_h
    if i % 2 == 0:
        row_bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4), y,
                                    Inches(12.5), row_h)
        row_bg.fill.solid()
        row_bg.fill.fore_color.rgb = RGBColor(0xEB, 0xF1, 0xF8)
        row_bg.line.fill.background()
    if i == 3:
        highlight = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4), y,
                                       Inches(12.5), row_h)
        highlight.fill.solid()
        highlight.fill.fore_color.rgb = RGBColor(0xDC, 0xFC, 0xE7)
        highlight.line.fill.background()
    add_text(s, lam, col_x[0] + Inches(0.1), y + Inches(0.12),
             col_w[0], Inches(0.3), size=13, bold=True, color=color)
    add_text(s, lpips, col_x[1] + Inches(0.1), y + Inches(0.12),
             col_w[1], Inches(0.3), size=13, bold=(i == 3), color=color)
    add_text(s, arc, col_x[2] + Inches(0.1), y + Inches(0.12),
             col_w[2], Inches(0.3), size=13, bold=(i == 3), color=color)
    add_text(s, flow, col_x[3] + Inches(0.1), y + Inches(0.12),
             col_w[3], Inches(0.3), size=13, bold=(i == 3), color=color)
    add_text(s, n, col_x[4] + Inches(0.1), y + Inches(0.12),
             col_w[4], Inches(0.3), size=13, color=color)

# Bottom callout — visual check
add_card(s, Inches(0.5), Inches(5.4), Inches(12.3), Inches(1.5),
         fill=RGBColor(0xDC, 0xFC, 0xE7), line_color=GREEN)
add_text(s, "Visual check on 7 prompts → motion preserved at λ=0.7 on every dynamic prompt tested.",
         Inches(0.7), Inches(5.55), Inches(11.9), Inches(0.4),
         size=14, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text(s, "PARTIAL outcome promoted to WIN.  λ = 0.7 is the locked Semester-2 operating point.",
         Inches(0.7), Inches(6.0), Inches(11.9), Inches(0.4),
         size=13, color=INK, align=PP_ALIGN.CENTER)
add_text(s, "ArcFace gain at λ=0.7:  +24 % relative  ·  LPIPS at λ=0.7:  −36 % relative",
         Inches(0.7), Inches(6.45), Inches(11.9), Inches(0.4),
         size=12, color=MIDBLUE, bold=True, align=PP_ALIGN.CENTER)

add_footer(s, 8, 14)


# =================================================================
# SLIDE 8 — E3: MIDDLE-FRAME (defensible null)
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "EXTENSION E3", "Middle-Frame vs Frame-0 Reference — Robustness Check")

add_text(s, "Pre-registered hypothesis", Inches(0.5), Inches(1.8),
         Inches(6.0), Inches(0.4), size=14, bold=True, color=NAVY)
add_text(s,
    "Middle frame (frame 8) carries more representative features than frame 0 — produces stronger temporal-consistency improvement.",
    Inches(0.5), Inches(2.3), Inches(6.0), Inches(1.4),
    size=12, color=INK)

# Results table
add_text(s, "Paired test at λ=0.5, N=39", Inches(0.5), Inches(3.7),
         Inches(6.0), Inches(0.4), size=14, bold=True, color=NAVY)
y = Inches(4.2)
rows = [
    ("Metric", "Frame-0", "Midframe", "Wilcoxon p", True),
    ("LPIPS-anchor", "0.1694", "0.1615", "0.036", False),
    ("ArcFace identity", "0.6534", "0.6336", "0.432", False),
]
for i, (col1, col2, col3, col4, is_header) in enumerate(rows):
    yy = y + i * Inches(0.5)
    if is_header:
        bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), yy,
                                 Inches(6.05), Inches(0.4))
        bar.fill.solid()
        bar.fill.fore_color.rgb = NAVY
        bar.line.fill.background()
    add_text(s, col1, Inches(0.55), yy + Inches(0.05),
             Inches(2.0), Inches(0.3), size=12,
             bold=is_header, color=WHITE if is_header else INK)
    add_text(s, col2, Inches(2.6), yy + Inches(0.05),
             Inches(1.2), Inches(0.3), size=12,
             bold=is_header, color=WHITE if is_header else INK)
    add_text(s, col3, Inches(3.9), yy + Inches(0.05),
             Inches(1.2), Inches(0.3), size=12,
             bold=is_header, color=WHITE if is_header else INK)
    add_text(s, col4, Inches(5.2), yy + Inches(0.05),
             Inches(1.2), Inches(0.3), size=12,
             bold=is_header, color=WHITE if is_header else INK)

add_text(s, "Holm threshold for 2 endpoints: α/2 = 0.025.  Neither metric survives.",
         Inches(0.5), Inches(5.8), Inches(6.0), Inches(0.5),
         size=11, color=MUTED)

# Right — verdict
add_card(s, Inches(7.0), Inches(1.8), Inches(6.0), Inches(5.0),
         fill=RGBColor(0xF1, 0xF5, 0xF9), line_color=MIDBLUE)
add_text(s, "VERDICT", Inches(7.2), Inches(2.0),
         Inches(5.6), Inches(0.4), size=14, bold=True, color=MIDBLUE, align=PP_ALIGN.CENTER)
add_text(s, "≈  NULL", Inches(7.2), Inches(2.5),
         Inches(5.6), Inches(1.0), size=44, bold=True, color=MIDBLUE, align=PP_ALIGN.CENTER)
add_text(s, "Defensible default", Inches(7.2), Inches(3.6),
         Inches(5.6), Inches(0.4), size=14, bold=True, color=INK, align=PP_ALIGN.CENTER)
add_text(s,
    "Reference-frame choice within {frame 0, frame 8} does not materially affect the result. "
    "Frame 0 retained as the default. "
    "A null result is also useful: it confirms we are NOT missing an easy improvement by leaving the reference frame unchanged.",
    Inches(7.2), Inches(4.2), Inches(5.6), Inches(2.5),
    size=12, color=INK)

add_footer(s, 9, 14)


# =================================================================
# SLIDE 9 — E4: FAILURE-TARGETED  (THE STAR)
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "EXTENSION E4 — STRONGEST FINDING", "Failure-Targeted Application Validates Sem-1 Taxonomy")

add_text(s,
    "Pre-registered hypothesis:  the Semester-1 failure taxonomy operationally predicts which prompts benefit most from carry-over.",
    Inches(0.5), Inches(1.75), Inches(12.3), Inches(0.6),
    size=13, color=INK)

# Table
header_y = Inches(2.6)
col_x = [Inches(0.5), Inches(4.5), Inches(7.0), Inches(9.5)]
col_w = [Inches(4.0), Inches(2.5), Inches(2.5), Inches(3.5)]
header_labels = ["Group", "Δ LPIPS-anchor", "Δ ArcFace", "Δ Flow error"]
header_bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4), header_y,
                                Inches(12.5), Inches(0.4))
header_bar.fill.solid()
header_bar.fill.fore_color.rgb = NAVY
header_bar.line.fill.background()
for x, w, lbl in zip(col_x, col_w, header_labels):
    add_text(s, lbl, x + Inches(0.1), header_y + Inches(0.05),
             w, Inches(0.3), size=12, bold=True, color=WHITE)

rows = [
    ("Predicted-BAD (n=24)  per Sem-1 taxonomy", "−0.0896", "+0.1295", "−5.07", GREEN, True),
    ("Predicted-GOOD (n=15)",                    "−0.0260", "+0.0738", "−1.66", INK, False),
    ("RATIO (bad / good)",                       "3.4 ×",   "1.7 ×",   "3.0 ×",  MIDBLUE, True),
]
row_y = header_y + Inches(0.5)
row_h = Inches(0.7)
for i, (label, lpips, arc, flow, color, bold) in enumerate(rows):
    y = row_y + i * row_h
    if i == 0 or i == 2:
        bg_color = RGBColor(0xDC, 0xFC, 0xE7) if i == 0 else RGBColor(0xE0, 0xF2, 0xFE)
        bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4), y,
                                 Inches(12.5), row_h)
        bar.fill.solid()
        bar.fill.fore_color.rgb = bg_color
        bar.line.fill.background()
    add_text(s, label, col_x[0] + Inches(0.1), y + Inches(0.2),
             col_w[0], Inches(0.4), size=12, bold=bold, color=color)
    add_text(s, lpips, col_x[1] + Inches(0.1), y + Inches(0.2),
             col_w[1], Inches(0.4), size=14, bold=bold, color=color)
    add_text(s, arc, col_x[2] + Inches(0.1), y + Inches(0.2),
             col_w[2], Inches(0.4), size=14, bold=bold, color=color)
    add_text(s, flow, col_x[3] + Inches(0.1), y + Inches(0.2),
             col_w[3], Inches(0.4), size=14, bold=bold, color=color)

# Bottom verdict
add_card(s, Inches(0.5), Inches(5.4), Inches(12.3), Inches(1.5),
         fill=NAVY, line_color=None)
add_text(s, "✓  WIN  ·  All three ratios clear the pre-registered 1.5× threshold.",
         Inches(0.7), Inches(5.55), Inches(11.9), Inches(0.4),
         size=16, bold=True, color=GREEN, align=PP_ALIGN.CENTER)
add_text(s,
    "The Sem-1 diagnostic taxonomy is operationally predictive — not just descriptive. "
    "This is the strongest piece of integration between the two semesters and the natural lead of any Discussion chapter.",
    Inches(0.7), Inches(6.05), Inches(11.9), Inches(0.8),
    size=12, color=WHITE, align=PP_ALIGN.CENTER)

add_footer(s, 10, 14)


# =================================================================
# SLIDE 10 — VISUAL CHECK FINDINGS
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "DISCUSSION", "Three Findings From the Visual Check")

findings = [
    ("FAILURE REDISTRIBUTION",
     "Basketball case",
     "Extra hand RESOLVED at λ=0.7, but duplicate basketball net APPEARS. The fix substitutes one hallucination for another. Net visual quality is better but the mechanism is more nuanced than pure removal.",
     RGBColor(0xF9, 0x73, 0x16)),
    ("METRIC BLINDNESS TO ANATOMICAL FIXES",
     "Violinist case",
     "The detached-finger artefact at λ=0.5 is visibly resolved at λ=0.7. NEITHER LPIPS nor ArcFace catches the improvement — the affected region is too small. Reinforces Sem-1 metric blind-spot finding.",
     RED),
    ("ROTATIONAL SUBJECTS ARE THE WEAKNESS",
     "Dancer case",
     "The ONLY prompt where carry-over at any λ is visually worse than baseline. Static frame-0 reference conflicts with rotational motion. Documented limitation → future-work direction: per-frame reference selection.",
     RGBColor(0x8B, 0x5C, 0xF6)),
]

card_h = Inches(1.5)
gap = Inches(0.2)
y0 = Inches(2.0)
for i, (label, case, body, color) in enumerate(findings):
    y = y0 + i * (card_h + gap)
    add_card(s, Inches(0.5), y, Inches(12.3), card_h,
             fill=WHITE, line_color=color)
    strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), y,
                               Inches(0.15), card_h)
    strip.fill.solid()
    strip.fill.fore_color.rgb = color
    strip.line.fill.background()
    add_text(s, label, Inches(0.8), y + Inches(0.15),
             Inches(6.0), Inches(0.4), size=14, bold=True, color=color)
    add_text(s, case, Inches(11.2), y + Inches(0.15),
             Inches(1.6), Inches(0.4), size=12, color=MUTED, align=PP_ALIGN.RIGHT, bold=True)
    add_text(s, body, Inches(0.8), y + Inches(0.6),
             Inches(12.0), card_h - Inches(0.7),
             size=12, color=INK)

add_footer(s, 11, 14)


# =================================================================
# SLIDE 11 — INTEGRATION
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "PROJECT INTEGRATION", "Diagnostic + Intervention as One Pipeline")

add_text(s, "The two semesters do NOT stand independently. They form one diagnostic-and-repair pipeline.",
         Inches(0.5), Inches(1.8), Inches(12.3), Inches(0.6),
         size=15, color=INK, bold=True)

# Pipeline flow with three big boxes + arrows
y = Inches(2.8)
boxes = [
    ("SEM 1\nDIAGNOSE",
     "9-metric framework\n6-category taxonomy\n24 annotations",
     MIDBLUE),
    ("SEM 2\nINTERVENE",
     "IP-Adapter carry-over\nλ = 0.7\nFrame-0 reference",
     MIDBLUE),
    ("E4\nTARGET",
     "Taxonomy predicts\nwhere intervention\nhelps most (3.4×)",
     GREEN),
]
box_w = Inches(3.8)
gap = Inches(0.5)
x0 = Inches(0.5)
for i, (title, body, color) in enumerate(boxes):
    x = x0 + i * (box_w + gap)
    add_card(s, x, y, box_w, Inches(2.5),
             fill=color if i == 2 else NAVY)
    add_text(s, title, x, y + Inches(0.3),
             box_w, Inches(0.8),
             size=24, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, body, x + Inches(0.2), y + Inches(1.3),
             box_w - Inches(0.4), Inches(1.1),
             size=13, color=RGBColor(0xBA, 0xE6, 0xFD), align=PP_ALIGN.CENTER)
    if i < 2:
        arrow_x = x + box_w + Inches(0.05)
        arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, arrow_x,
                                   y + Inches(1.1), Inches(0.35), Inches(0.3))
        arrow.fill.solid()
        arrow.fill.fore_color.rgb = NAVY
        arrow.line.fill.background()

# Bottom takeaway
add_card(s, Inches(0.5), Inches(5.8), Inches(12.3), Inches(1.2),
         fill=RGBColor(0xE0, 0xF2, 0xFE), line_color=MIDBLUE)
add_text(s, "Sem-1 produces a diagnostic.  Sem-2 produces an intervention.  E4 proves the diagnostic PREDICTS where the intervention helps most.",
         Inches(0.7), Inches(5.95), Inches(11.9), Inches(0.4),
         size=14, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
add_text(s, "Strongest single result of the project — and the reason the two semesters together are more than the sum of their parts.",
         Inches(0.7), Inches(6.45), Inches(11.9), Inches(0.4),
         size=12, color=INK, align=PP_ALIGN.CENTER, font="Arial")

add_footer(s, 12, 14)


# =================================================================
# SLIDE 12 — DELIVERABLES + FUTURE WORK
# =================================================================
s = add_blank_slide()
add_bg(s)
add_slide_header(s, "DELIVERABLES & FUTURE WORK", "What Ships, What's Next")

# Two columns
add_text(s, "Delivered", Inches(0.5), Inches(1.8),
         Inches(6.0), Inches(0.4), size=18, bold=True, color=NAVY)

delivered = [
    "Carry-over generator script (Python)",
    "234 generated videos (39 baseline + 195 carry-over variants)",
    "9-metric outputs on all 234 videos + RAFT flow scores",
    "Pre-registered extensions plan + paired-stats with Holm-Bonferroni",
    "Sem-2 report (~11,400 words, 40+ pages)",
    "Two addendum Word documents",
    "Updated HTML demo, single-page summary view",
    "Total compute cost across both semesters:  ~€5 – 7",
]
add_bullets(s, delivered, Inches(0.7), Inches(2.4), Inches(6.0), Inches(4.5),
            size=13, bullet_size=14, bullet_color=GREEN, line_spacing=Pt(8))

# Divider
div = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.8), Inches(1.8),
                         Inches(0.03), Inches(5.0))
div.fill.solid()
div.fill.fore_color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
div.line.fill.background()

# Future work
add_text(s, "Future work", Inches(7.0), Inches(1.8),
         Inches(6.0), Inches(0.4), size=18, bold=True, color=NAVY)

future = [
    "Per-frame reference selection for rotational subjects",
    "DINO encoder variant of IP-Adapter (better spatial structure)",
    "Cross-model port: CogVideoX, Stable Video Diffusion",
    "Extended lambda sweep (λ=0.85) to find the dose-response peak",
    "Inter-rater study on visual annotations",
    "Specialised hand-region metric for anatomical micro-failures",
]
add_bullets(s, future, Inches(7.0), Inches(2.4), Inches(6.0), Inches(4.5),
            size=13, bullet_size=14, bullet_color=MIDBLUE, line_spacing=Pt(8))

add_footer(s, 13, 14)


# =================================================================
# SLIDE 13 — CLOSING
# =================================================================
s = add_blank_slide()
add_bg(s, NAVY)

line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(0.9),
                          Inches(2.3), Inches(0.04))
line.fill.solid()
line.fill.fore_color.rgb = RGBColor(0x0E, 0xA5, 0xE9)
line.line.fill.background()

add_text(s, "Summary",
         Inches(0.5), Inches(1.3), Inches(12.3), Inches(0.6),
         size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# Three columns of headline numbers
panels = [
    ("LPIPS\nanchor", "−36 %", "Δ at λ=0.7"),
    ("ArcFace\nidentity", "+24 %", "10 / 13 detected"),
    ("RAFT\nflow error", "−46 %", "robust to estimator"),
    ("Failure-targeted\neffect ratio", "3.4 ×", "bad : good"),
]
y = Inches(2.7)
panel_w = Inches(3.0)
gap = Inches(0.15)
x0 = Inches(0.55)
for i, (label, value, sub) in enumerate(panels):
    x = x0 + i * (panel_w + gap)
    add_card(s, x, y, panel_w, Inches(2.4),
             fill=RGBColor(0x24, 0x35, 0x59), line_color=None)
    add_text(s, value, x, y + Inches(0.4), panel_w, Inches(1.0),
             size=44, bold=True, color=RGBColor(0x68, 0xD3, 0x91), align=PP_ALIGN.CENTER)
    add_text(s, label, x, y + Inches(1.4), panel_w, Inches(0.5),
             size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, sub, x, y + Inches(1.9), panel_w, Inches(0.4),
             size=11, color=RGBColor(0xBA, 0xE6, 0xFD), align=PP_ALIGN.CENTER)

# Bottom
add_text(s, "All pre-registered primary endpoints met under Holm-Bonferroni.",
         Inches(0.5), Inches(5.6), Inches(12.3), Inches(0.4),
         size=14, color=RGBColor(0x7D, 0xD3, 0xFC), align=PP_ALIGN.CENTER, bold=True)
add_text(s, "Project complete  ·  ~10 weeks ahead of the original 16-week timeline.",
         Inches(0.5), Inches(6.0), Inches(12.3), Inches(0.4),
         size=12, color=RGBColor(0xBA, 0xE6, 0xFD), align=PP_ALIGN.CENTER)
add_text(s, "Thank you  ·  Questions?",
         Inches(0.5), Inches(6.7), Inches(12.3), Inches(0.6),
         size=24, bold=True, color=WHITE, align=PP_ALIGN.CENTER)


# =================================================================
prs.save(OUT)
print(f"Wrote {OUT}")
print(f"Slides: {len(prs.slides)}")
print(f"Size: {OUT.stat().st_size / 1024:.1f} KB")
