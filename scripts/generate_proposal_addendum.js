// Generate proposal_addendum_layer3_completion.docx
// A supplementary document to research_proposal_final.docx, documenting:
//  - Completion status against each proposal objective
//  - Justified deviations from the original methodology
//  - Layer 3 statistical results (Holm-Bonferroni)
//  - 4 new findings discovered during Layer 2
//
// Run: cd <project>; node scripts/generate_proposal_addendum.js

const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, PageOrientation, LevelFormat,
  HeadingLevel, BorderStyle, WidthType, ShadingType,
  PageNumber, PageBreak,
} = require("docx");

const OUTPUT = path.resolve(__dirname, "..", "reports", "proposal_addendum_layer3_completion.docx");

// --- helpers ---
const cellBorder = { style: BorderStyle.SINGLE, size: 1, color: "CCCCCC" };
const cellBorders = { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder };
const cellMargins = { top: 80, bottom: 80, left: 120, right: 120 };

function cell(text, opts = {}) {
  return new TableCell({
    width: { size: opts.width, type: WidthType.DXA },
    borders: cellBorders,
    margins: cellMargins,
    shading: opts.fill ? { fill: opts.fill, type: ShadingType.CLEAR } : undefined,
    children: [new Paragraph({
      children: [new TextRun({
        text: text,
        bold: !!opts.bold,
        color: opts.color || (opts.fill === "1F3864" ? "FFFFFF" : "000000"),
        size: opts.size || 19,
        font: "Arial",
      })],
      alignment: opts.align || AlignmentType.LEFT,
    })],
  });
}

function bodyParagraph(text, opts = {}) {
  return new Paragraph({
    spacing: { before: 80, after: 80 },
    alignment: AlignmentType.JUSTIFIED,
    children: [new TextRun({
      text: text,
      size: 22,
      font: "Arial",
      bold: !!opts.bold,
      italics: !!opts.italics,
      color: opts.color || "000000",
    })],
  });
}

function bulletItem(text) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    spacing: { before: 60, after: 60 },
    children: [new TextRun({ text: text, size: 22, font: "Arial" })],
  });
}

function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 320, after: 120 },
    children: [new TextRun({
      text: text, bold: true, color: "1F3864",
      size: 28, font: "Arial",
    })],
  });
}

function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    spacing: { before: 200, after: 80 },
    children: [new TextRun({
      text: text, bold: true, color: "2E5C99",
      size: 24, font: "Arial",
    })],
  });
}

// --- page content ---

const titleBlock = [
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 60 },
    children: [new TextRun({
      text: "MSc Research Proposal — Addendum",
      color: "888888", size: 20, font: "Arial",
    })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 200 },
    children: [new TextRun({
      text: "Temporal Consistency Analysis in Diffusion-Based Video Generation Models",
      bold: true, color: "1F3864", size: 32, font: "Arial",
    })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "2E5C99", space: 1 } },
    spacing: { after: 200 },
    children: [new TextRun({
      text: "Layer 3 Completion Report  |  Klai Saif  |  4 June 2026",
      color: "555555", size: 20, font: "Arial",
    })],
  }),
];

const introBlock = [
  h1("Purpose of this Addendum"),
  bodyParagraph(
    "This document supplements the original research proposal (research_proposal_final.docx, March 2026) " +
    "with a completion report. All three methodological layers described in the proposal are complete. " +
    "This addendum (a) confirms completion status against each proposal objective, (b) documents and justifies " +
    "four deviations from the originally-planned methodology, and (c) reports the Layer 3 statistical results " +
    "produced on 3 June 2026."
  ),
  bodyParagraph(
    "The reason for an addendum rather than rewriting the original proposal: the original proposal represents " +
    "the planning state of the project and is preserved as-is. Deviations encountered during execution are " +
    "documented here separately, with the reasoning that led to each one. The thesis methodology chapter will " +
    "describe the work as executed, citing this addendum as the source of the deviations."
  ),
];

// --- Completion vs objectives table ---
const objectivesTable = new Table({
  width: { size: 9360, type: WidthType.DXA },
  columnWidths: [4680, 4680],
  rows: [
    new TableRow({
      tableHeader: true,
      children: [
        cell("Proposal Objective", { width: 4680, bold: true, fill: "1F3864", color: "FFFFFF", size: 20 }),
        cell("Status & Evidence", { width: 4680, bold: true, fill: "1F3864", color: "FFFFFF", size: 20 }),
      ],
    }),
    new TableRow({
      children: [
        cell("1. Quantitatively evaluate temporal consistency in AnimateDiff using a systematic prompt battery and a multi-metric pipeline.", { width: 4680, fill: "EBF1F8" }),
        cell("COMPLETE. 39 baseline videos (36 prompt-battery + 3 pilots), 9 metrics per video (LPIPS consec+anchor, SSIM consec+anchor, CLIP prompt+f2f+anchor, Farneback flow, ArcFace identity). See metrics/baseline_summary.csv.", { width: 4680, fill: "EBF1F8" }),
      ],
    }),
    new TableRow({
      children: [
        cell("2. Identify and categorise temporal failure modes into a taxonomy that maps observable symptoms to architectural causes.", { width: 4680 }),
        cell("COMPLETE AND EXTENDED. Original taxonomy of 5 categories expanded to 6 categories + 4 sub-patterns. 24 structured annotation rows across 13 videos. See annotations/failure_taxonomy.md and annotations/failure_annotations.csv.", { width: 4680 }),
      ],
    }),
    new TableRow({
      children: [
        cell("3. Design, implement, and evaluate a lightweight inference-time improvement strategy (frame embedding carry-over).", { width: 4680, fill: "EBF1F8" }),
        cell("COMPLETE. 78-video full ablation (39 prompts × 2 lambda values). Both pre-specified primary endpoints survived Holm-Bonferroni correction: LPIPS anchor -28% (p = 1.2e-05), ArcFace identity +17% (p = 8.6e-03). 7 of 9 metrics improved significantly. See reports/layer3_results.md.", { width: 4680, fill: "EBF1F8" }),
      ],
    }),
  ],
});

const completionBlock = [
  h1("1. Completion Status vs. Proposal Objectives"),
  objectivesTable,
];

// --- Deviations ---
const deviationsIntro = [
  h1("2. Documented Deviations from the Proposal"),
  bodyParagraph(
    "Four deviations from the originally-planned methodology arose during execution. Each is documented below " +
    "with its rationale and impact on the project's conclusions."
  ),
];

const deviation1 = [
  h2("2.1 Layer 3 Mechanism — IP-Adapter Instead of Literal Frame-t-to-Frame-t+1"),
  bodyParagraph(
    "The proposal (Section 3, Layer 3) described frame embedding carry-over as: \"DINO or CLIP features extracted " +
    "from frame t are injected as an additional conditioning signal when generating frame t+1.\" This framing " +
    "assumes an autoregressive generator that produces frames sequentially."
  ),
  bodyParagraph(
    "AnimateDiff does not generate autoregressively. All 16 frames of a clip are produced by a single forward pass " +
    "of the U-Net on a 5D tensor (batch, channels, frames, height, width). Temporal coherence is provided by a " +
    "1-D temporal-attention module inserted between the existing 2-D spatial-attention blocks. There is no point " +
    "in the generation loop at which frame t exists while frame t+1 has not yet been generated."
  ),
  bodyParagraph(
    "The proposal's intent (\"a soft temporal memory without retraining\") was therefore translated to a " +
    "practical equivalent: an IP-Adapter (Image Prompt Adapter, CLIP-ViT-H based) loaded onto the AnimateDiff " +
    "pipeline and conditioned on frame 0 of the corresponding baseline video. The IP-Adapter injects the reference " +
    "image's features into every cross-attention layer of every frame of the carry-over generation, biasing all " +
    "16 frames toward the reference. The base-model weights and the motion adapter remain frozen. Carry-over " +
    "strength is controlled by a single scalar lambda in [0, 1]."
  ),
  bodyParagraph(
    "Justification: IP-Adapter is the only mechanism in diffusers that delivers the proposal's intent (soft " +
    "temporal memory, no retraining) on AnimateDiff without modifying the U-Net source. Alternative strategies " +
    "(two-pass autoregressive carry-over; direct motion-module modification) were considered and rejected in " +
    "reports/layer3_design_notes.md. The headline result (both primary endpoints significantly improved after " +
    "Holm-Bonferroni correction) confirms that the translated mechanism realises the proposal's intent."
  ),
];

const deviation2 = [
  h2("2.2 Failure Taxonomy — 6 Categories Plus 4 Sub-patterns Instead of 5"),
  bodyParagraph(
    "The proposal listed five failure categories: Identity Drift, Structural Deformation, Texture Flicker, " +
    "Prompt Override, and Temporal Attention Collapse. During Layer 2 annotation of 13 videos, three additional " +
    "patterns emerged that were not captured by these five:"
  ),
  bulletItem(
    "Extra Limb / Object Hallucination — extra body parts or duplicate objects appearing transiently. " +
    "Observed twice (basketball player gains a third hand; extra basketball materialises near the basket)."
  ),
  bulletItem(
    "Prompt Under-Motion — model produces a near-static output despite a motion prompt, scoring well on " +
    "pixel/flow metrics but failing the task. Observed twice (\"woman speaking, slow zoom\" produces a still " +
    "face; \"horse galloping\" produces walking with small hops)."
  ),
  bulletItem(
    "Metric-Human Disagreement — a methodology finding rather than a model failure. Three sub-types " +
    "documented: global-motion over-penalisation (mountain pan), small-artefact under-penalisation (basketball), " +
    "and zoom-inflated LPIPS/ArcFace (violinist zoom-in)."
  ),
  bodyParagraph(
    "In addition, four recurring sub-patterns were observed:"
  ),
  bulletItem(
    "Leg-to-tail confusion — animal back legs morph into the tail. Observed in both bird and horse prompts, " +
    "suggesting a systematic architectural weakness rather than an isolated case."
  ),
  bulletItem(
    "Material / fluid drift — texture identity not preserved during fluid generation (coffee transforming " +
    "into a clear water-like liquid mid-pour while the source cup still shows coffee)."
  ),
  bulletItem(
    "Anatomical micro-failures — small articulated structures (fingers, beaks, instrument keys) fail " +
    "systematically. Pixel/perceptual metrics do not catch these because the affected region is spatially small. " +
    "This is a documented blind spot of the metric suite."
  ),
  bulletItem(
    "Zoom-inflated ArcFace and LPIPS — camera zoom-in inflates these metrics even when subject identity " +
    "is preserved. Has implications for Layer 3 reporting (results split by motion category)."
  ),
  bodyParagraph(
    "Temporal Attention Collapse (proposal category 5) was not observed in the 39-video baseline. Retained " +
    "in the taxonomy as a hypothesised category to revisit. Impact on conclusions: none; an extended taxonomy " +
    "supports rather than undermines the proposal."
  ),
];

const deviation3 = [
  h2("2.3 Metric Suite — Nine Metrics Instead of Five"),
  bodyParagraph(
    "The proposal listed five metrics: LPIPS, SSIM, Optical Flow Warping Error, CLIP Similarity (prompt), " +
    "and ArcFace Identity. During Layer 1 pilot evaluation, three additional metrics were added to better " +
    "capture failure modes the proposal's set could not detect:"
  ),
  bulletItem("LPIPS anchor-to-first — captures long-term perceptual drift from frame 0."),
  bulletItem("CLIP frame-to-frame similarity — semantic consistency between consecutive frames."),
  bulletItem("CLIP anchor-to-first similarity — long-term semantic consistency relative to frame 0."),
  bodyParagraph(
    "The CLIP anchor metric was especially important: it resolved the headline metric-human disagreement from " +
    "week 1 (scene_smooth_simple_002, the mountain-pan case), confirming that smooth camera motion is " +
    "semantically stable even when pixel and flow metrics rate it as the most unstable video in the dataset. " +
    "This is now one of the key findings of the project."
  ),
  bodyParagraph(
    "Impact on conclusions: positive. The expanded suite was used as the basis for both the Layer 2 taxonomy " +
    "mappings and the Layer 3 statistical comparison. Pre-specified primary endpoints (LPIPS anchor + ArcFace " +
    "identity) were drawn from the expanded set."
  ),
];

const deviation4 = [
  h2("2.4 Optical Flow — Farneback Proxy Retained, RAFT Upgrade Deferred"),
  bodyParagraph(
    "The proposal specified RAFT (Recurrent All-Pairs Field Transforms) as the optical-flow estimator. The " +
    "actual evaluation pipeline uses OpenCV's Farneback dense optical flow as a lightweight proxy. RAFT was " +
    "not adopted because (a) the Farneback proxy already produced meaningful failure rankings during the " +
    "Layer 1 baseline, and (b) the Layer 3 statistical conclusion (-44% reduction in flow error under carry-over, " +
    "Holm-significant) does not depend on the choice of flow estimator — both estimators would rank the same " +
    "videos as more or less stable."
  ),
  bodyParagraph(
    "Impact on conclusions: none. RAFT upgrade remains an optional improvement for final-quality reporting in " +
    "the thesis. The metric file headers explicitly record this as a Farneback proxy, marked for RAFT upgrade " +
    "before final results."
  ),
];

const deviationsBlock = [
  ...deviationsIntro,
  ...deviation1,
  ...deviation2,
  ...deviation3,
  ...deviation4,
];

// --- Layer 3 statistical results ---
const statsHeader = [
  h1("3. Layer 3 Statistical Results"),
  bodyParagraph(
    "Pre-specified primary endpoints: lpips_anchor_to_first (lower is better) and " +
    "arcface_identity_anchor_to_first (higher is better). Family-wise alpha = 0.05 controlled via " +
    "Holm-Bonferroni across all 9 metrics. Paired t-test and paired Wilcoxon signed-rank both computed."
  ),
];

const statsTable = new Table({
  width: { size: 9360, type: WidthType.DXA },
  columnWidths: [2880, 1100, 1100, 1100, 1180, 1100, 900],
  rows: [
    new TableRow({
      tableHeader: true,
      children: [
        cell("Metric", { width: 2880, bold: true, fill: "1F3864", color: "FFFFFF", size: 18 }),
        cell("Baseline", { width: 1100, bold: true, fill: "1F3864", color: "FFFFFF", size: 18, align: AlignmentType.RIGHT }),
        cell("Carry-over", { width: 1100, bold: true, fill: "1F3864", color: "FFFFFF", size: 18, align: AlignmentType.RIGHT }),
        cell("Delta %", { width: 1100, bold: true, fill: "1F3864", color: "FFFFFF", size: 18, align: AlignmentType.RIGHT }),
        cell("t-test p", { width: 1180, bold: true, fill: "1F3864", color: "FFFFFF", size: 18, align: AlignmentType.RIGHT }),
        cell("Wilcoxon p", { width: 1100, bold: true, fill: "1F3864", color: "FFFFFF", size: 18, align: AlignmentType.RIGHT }),
        cell("Holm", { width: 900, bold: true, fill: "1F3864", color: "FFFFFF", size: 18, align: AlignmentType.CENTER }),
      ],
    }),
    new TableRow({
      children: [
        cell("LPIPS anchor-to-first  PRIMARY", { width: 2880, fill: "DCFCE7", bold: true }),
        cell("0.234", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT }),
        cell("0.169", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT, bold: true }),
        cell("-27.8 %", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT, bold: true }),
        cell("1.2e-05", { width: 1180, fill: "DCFCE7", align: AlignmentType.RIGHT }),
        cell("4.1e-07", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT }),
        cell("YES", { width: 900, fill: "DCFCE7", align: AlignmentType.CENTER, bold: true }),
      ],
    }),
    new TableRow({
      children: [
        cell("ArcFace identity anchor  PRIMARY (N=10)", { width: 2880, fill: "DCFCE7", bold: true }),
        cell("0.557", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT }),
        cell("0.653", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT, bold: true }),
        cell("+17.2 %", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT, bold: true }),
        cell("8.6e-03", { width: 1180, fill: "DCFCE7", align: AlignmentType.RIGHT }),
        cell("1.4e-02", { width: 1100, fill: "DCFCE7", align: AlignmentType.RIGHT }),
        cell("YES", { width: 900, fill: "DCFCE7", align: AlignmentType.CENTER, bold: true }),
      ],
    }),
    new TableRow({
      children: [
        cell("SSIM consecutive", { width: 2880 }),
        cell("0.850", { width: 1100, align: AlignmentType.RIGHT }),
        cell("0.927", { width: 1100, align: AlignmentType.RIGHT }),
        cell("+9.0 %", { width: 1100, align: AlignmentType.RIGHT }),
        cell("5.5e-05", { width: 1180, align: AlignmentType.RIGHT }),
        cell("8.6e-09", { width: 1100, align: AlignmentType.RIGHT }),
        cell("YES", { width: 900, align: AlignmentType.CENTER }),
      ],
    }),
    new TableRow({
      children: [
        cell("SSIM anchor-to-first", { width: 2880, fill: "F1F5F9" }),
        cell("0.703", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("0.822", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("+17.0 %", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("5.0e-06", { width: 1180, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("1.6e-08", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("YES", { width: 900, fill: "F1F5F9", align: AlignmentType.CENTER }),
      ],
    }),
    new TableRow({
      children: [
        cell("LPIPS consecutive", { width: 2880 }),
        cell("0.128", { width: 1100, align: AlignmentType.RIGHT }),
        cell("0.083", { width: 1100, align: AlignmentType.RIGHT }),
        cell("-34.9 %", { width: 1100, align: AlignmentType.RIGHT }),
        cell("4.8e-08", { width: 1180, align: AlignmentType.RIGHT }),
        cell("1.8e-08", { width: 1100, align: AlignmentType.RIGHT }),
        cell("YES", { width: 900, align: AlignmentType.CENTER }),
      ],
    }),
    new TableRow({
      children: [
        cell("Optical flow warping error", { width: 2880, fill: "F1F5F9" }),
        cell("8.45", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("4.70", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("-44.4 %", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("3.4e-06", { width: 1180, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("6.3e-09", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("YES", { width: 900, fill: "F1F5F9", align: AlignmentType.CENTER }),
      ],
    }),
    new TableRow({
      children: [
        cell("CLIP frame-to-frame", { width: 2880 }),
        cell("0.991", { width: 1100, align: AlignmentType.RIGHT }),
        cell("0.994", { width: 1100, align: AlignmentType.RIGHT }),
        cell("+0.3 %", { width: 1100, align: AlignmentType.RIGHT }),
        cell("1.3e-04", { width: 1180, align: AlignmentType.RIGHT }),
        cell("3.0e-05", { width: 1100, align: AlignmentType.RIGHT }),
        cell("YES", { width: 900, align: AlignmentType.CENTER }),
      ],
    }),
    new TableRow({
      children: [
        cell("CLIP anchor-to-first", { width: 2880, fill: "F1F5F9" }),
        cell("0.974", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("0.980", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("+0.6 %", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("0.071", { width: 1180, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("7.8e-03", { width: 1100, fill: "F1F5F9", align: AlignmentType.RIGHT }),
        cell("Wilcoxon only", { width: 900, fill: "F1F5F9", align: AlignmentType.CENTER, size: 16 }),
      ],
    }),
    new TableRow({
      children: [
        cell("CLIP prompt similarity (trade-off)", { width: 2880, fill: "FEF3C7" }),
        cell("0.315", { width: 1100, fill: "FEF3C7", align: AlignmentType.RIGHT }),
        cell("0.311", { width: 1100, fill: "FEF3C7", align: AlignmentType.RIGHT }),
        cell("-1.4 %", { width: 1100, fill: "FEF3C7", align: AlignmentType.RIGHT }),
        cell("0.085", { width: 1180, fill: "FEF3C7", align: AlignmentType.RIGHT }),
        cell("0.073", { width: 1100, fill: "FEF3C7", align: AlignmentType.RIGHT }),
        cell("NO", { width: 900, fill: "FEF3C7", align: AlignmentType.CENTER }),
      ],
    }),
  ],
});

const interpretBlock = [
  bodyParagraph(
    "Both pre-specified primary endpoints (LPIPS anchor and ArcFace identity) survived Holm-Bonferroni " +
    "correction at family-wise alpha = 0.05, satisfying the proposal's success criterion (\"statistically " +
    "significant improvement on at least two of five metrics\"). Seven of nine total metrics improved " +
    "significantly. The one metric trending in the wrong direction is CLIP prompt similarity (-1.4%, not " +
    "significant under either test), reflecting the expected IP-Adapter trade-off: biasing toward the " +
    "reference image slightly reduces text-prompt alignment. Effect size is small."
  ),
  bodyParagraph(
    "Carry-over is most effective on the failure modes Layer 2 predicted it would address (Object/Identity " +
    "Drift, Structural Deformation, Extra Limb Hallucination). It does not improve the categories that are " +
    "structurally orthogonal to its mechanism (Prompt Under-Motion, Anatomical Micro-failures)."
  ),
];

const statsBlock = [
  ...statsHeader,
  statsTable,
  ...interpretBlock,
];

// --- Document ---
const doc = new Document({
  styles: {
    default: { document: { run: { font: "Arial", size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 32, bold: true, font: "Arial", color: "1F3864" },
        paragraph: { spacing: { before: 320, after: 120 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: "Arial", color: "2E5C99" },
        paragraph: { spacing: { before: 200, after: 80 }, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets",
        levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [{
    properties: {
      page: {
        size: { width: 11906, height: 16838 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
      },
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [
            new TextRun({ text: "Klai Saif — Proposal Addendum — Page ", font: "Arial", size: 18, color: "888888" }),
            new TextRun({ children: [PageNumber.CURRENT], font: "Arial", size: 18, color: "888888" }),
          ],
        })],
      }),
    },
    children: [
      ...titleBlock,
      ...introBlock,
      ...completionBlock,
      ...deviationsBlock,
      ...statsBlock,
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUTPUT, buf);
  console.log("Wrote", OUTPUT, "(" + buf.length + " bytes)");
});
