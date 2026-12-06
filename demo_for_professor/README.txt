==============================================================
  KLAI SAIF — Temporal Consistency in AnimateDiff
  MSc Research Activity (Semester 1 + Semester 2)
  June 2026
==============================================================

This package contains the full result set for the MSc research
project on temporal consistency in open video diffusion models.
Both semesters are documented here and can be presented at the
same meeting.

==============================================================
  HOW TO VIEW
==============================================================

1. Open "KLAI SAIF - Research Demo.html" in any modern web
   browser (Chrome, Firefox, Edge, Safari). Double-click should
   work; no installation needed.

   The demo is a single-page summary with embedded charts,
   sample videos, and the headline results from both semesters.

2. For the formal written reports, see the "report/" sub-folder:

     semester1_report.docx   ......  Semester 1 — Diagnostic
                                      framework and failure
                                      taxonomy (Layers 1 and 2).

     semester2_report.docx   ......  Semester 2 — Inference-time
                                      intervention via IP-Adapter
                                      carry-over, plus four
                                      pre-registered robustness
                                      extensions (Layer 3 + E1..E4).

3. Supporting documents in "report/":

     proposal_addendum_layer3_completion.docx
            Companion to the original proposal, documenting the
            executed-vs-planned deviations and the Layer-3
            statistical results.

     sem2_addendum_extensions.docx
            Companion document covering the four Semester-2
            robustness extensions, with pre-registered success
            criteria and outcomes.

     baseline_summary.csv
            Per-video metric values across the 39-prompt
            evaluation battery.

     human_vs_auto_comparison.csv
            Human-vs-automatic-metric agreement table over
            13 manually inspected videos.

==============================================================
  PACKAGE CONTENTS
==============================================================

  KLAI SAIF - Research Demo.html  Main single-page demo
  README.txt                       This file
  assets/
      figures/                     Charts embedded in the demo
      videos/                      Sample GIF clips embedded
                                   in the demo
  report/
      semester1_report.docx        Sem-1 full report
      semester2_report.docx        Sem-2 full report
      proposal_addendum_layer3_completion.docx
      sem2_addendum_extensions.docx
      baseline_summary.csv
      human_vs_auto_comparison.csv
      professor_update_baseline_results.docx
                                   (Earlier interim update kept
                                    for historical context.)

==============================================================
  HEADLINE NUMBERS
==============================================================

  Total videos generated:          234 (39 baseline + 195 carry-over)
  Automatic metrics per video:     9  (+ RAFT in extensions = 10)
  Failure categories identified:   6 + 4 sub-patterns
  Manually annotated videos:       13 (24 structured rows)

  Layer 3 main result (paired, N=39, Holm-Bonferroni alpha=0.05):
    LPIPS anchor-to-first       : -36 % relative at lambda=0.7
    ArcFace identity preservation: +24 % relative at lambda=0.7
    Optical flow (RAFT)          : -46 % under carry-over
    7 of 9 metrics significantly improved

  Pre-registered extensions:
    E1 — RAFT vs Farneback ........  WIN
    E2 — Lambda sweep .............  WIN (after visual check)
    E3 — Middle-frame reference ...  NULL (defensible default)
    E4 — Failure-targeted .........  WIN (3.4x larger effect on
                                          predicted-bad prompts)

==============================================================
  CONTACT
==============================================================

  Author: Klai Saif
  Programme: MSc Artificial Intelligence
  Academic year: 2025-2026
