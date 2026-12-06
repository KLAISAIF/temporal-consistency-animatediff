# Meeting With Professor — Presentation Script

**Total time target: 15–25 minutes** (5–10 min talk + 10–15 min Q&A).

You are presenting both semesters at once. The professor's framing: two research activities that together form a diagnostic-and-repair pipeline for AnimateDiff temporal consistency.

## Setup (do before the meeting)

1. Open the demo HTML in your browser: double-click `demo_for_professor/KLAI SAIF - Research Demo.html`.
   You should see the navy hero with "Temporal Consistency in AnimateDiff" + your name + June 2026 + the four headline stat cards.
2. Have Word open with both reports ready:
   - `reports/semester1_report.docx`
   - `reports/semester2_report.docx`
3. Optional: have a few sample GIFs open in the background from `videos_by_prompt/` to switch to live if the professor asks for visual examples (recommended: `human_dynamic_simple_001/` for the basketball case — it shows the dramatic Sem-2 improvement).

## Talk script (≈8 minutes if you read it; faster if you riff)

### 1. Opening — 30 seconds

> "The project is a two-stage study of temporal consistency in AnimateDiff — the open-source video diffusion model. Semester 1 was the diagnostic stage: I built a multi-metric evaluation framework and a failure taxonomy. Semester 2 was the intervention stage: I implemented an inference-time fix using IP-Adapter and validated it against the Sem-1 baseline with paired statistical tests."

### 2. Headline numbers — 1 minute

Point at the hero stats on the demo HTML.

> "234 total videos generated, 10 metrics per video, both pre-registered primary endpoints statistically significant after Holm-Bonferroni correction, and a 6-category failure taxonomy with 4 sub-patterns. The intervention reduces perceptual drift by 36% and improves face identity preservation by 24% at the operating point I locked."

### 3. Semester 1 — 2 minutes

Scroll to the "Research Findings — Layers 1 + 2" section.

> "Sem-1 had three deliverables. First, a balanced 39-prompt battery — 3 subjects × 3 motion types × 2 complexity levels, plus 3 pilots, all with fixed seeds for reproducibility.
>
> Second, a 9-metric evaluation pipeline. I started from the 5 metrics the proposal specified — SSIM, LPIPS, optical flow, CLIP-prompt, ArcFace — and added 4 more during the pilot phase: LPIPS anchor-to-first for long-term perceptual drift, CLIP frame-to-frame for semantic continuity, CLIP anchor-to-first for long-term semantic drift, and SSIM anchor-to-first for long-term pixel drift. The additions are motivated in the report.
>
> Third, a 6-category failure taxonomy. Two of the categories — Extra Limb / Object Hallucination and Prompt Under-Motion — were added empirically during annotation; one of the proposal's original five was not observed.
>
> The most interesting Sem-1 finding is what I call metric–human disagreement. The video that pixel metrics rank as the worst in the dataset — a smooth mountain camera pan — looks completely fine to a human viewer. CLIP anchor-to-first confirms the scene is semantically stable. The pixel metrics are over-penalising the camera motion. This is the basis for adding CLIP anchor to the suite and is documented as a methodology contribution."

(If the professor wants to see the mountain-pan case, scroll to the "Surprise Panel" section that shows the metric-vs-human disagreement visually.)

### 4. Semester 2 — 3 minutes

Scroll to the navy "Layer 3 — Frame Embedding Carry-Over" section.

> "Sem-2 used the IP-Adapter mechanism to apply a soft visual memory to all 16 frames of a re-generation, conditioned on frame 0 of the Sem-1 baseline. Same prompt, same seed, same all other settings — only IP-Adapter is added, with a strength parameter λ.
>
> The proposal originally framed this as autoregressive — inject frame t features into frame t+1 generation. AnimateDiff doesn't generate autoregressively — all 16 frames come out of one parallel U-Net pass — so I adapted the proposal's intent to IP-Adapter, which is the closest off-the-shelf equivalent. The deviation is documented in the design notes and in the proposal addendum.
>
> The main experiment ran 78 carry-over videos at λ ∈ {0.3, 0.5} paired against the Sem-1 baseline. Both pre-specified primary endpoints — LPIPS anchor-to-first and ArcFace identity — improve at Holm-Bonferroni-significant levels. Seven of nine total metrics improve significantly. One — CLIP prompt similarity — drops by 1.4%, which is the expected IP-Adapter trade-off and is not significant after correction.
>
> I then ran four pre-registered extensions to characterise the intervention beyond a single point estimate."

Scroll to the Sem-2 Extensions section.

> "E1 was the RAFT optical flow upgrade. The proposal had specified RAFT; the Sem-1 pipeline used Farneback as a proxy. E1 closes that gap. The two estimators correlate at Spearman ρ = 0.98 on baselines, and the carry-over flow improvement holds under RAFT at 46% — same finding, better estimator.
>
> E2 was the λ sweep. I tested λ ∈ {0.2, 0.7} on top of the existing {0.3, 0.5}. All three primary metrics improve monotonically across the range; no peak observed. I did a visual check on seven prompts to confirm λ=0.7 doesn't freeze the videos — motion is preserved everywhere — and locked λ=0.7 as the operating point.
>
> E3 was the middle-frame reference ablation. Replacing frame 0 with frame 8 as the IP-Adapter reference produced no Holm-significant improvement on either primary endpoint. Frame 0 is retained as the defensible default.
>
> E4 was the most interesting result. I used the Sem-1 taxonomy to predict which prompts would benefit from carry-over — predicted-bad set if baseline SSIM-anchor was below median or LPIPS-anchor above median or annotated as severe deformation. The predicted-bad set sees 3.4× larger LPIPS improvement than the predicted-good set, and 1.7× larger ArcFace improvement. The Sem-1 diagnostic taxonomy is operationally predictive of where the Sem-2 intervention helps most. This is the strongest piece of integration between the two semesters."

### 5. Three findings from the visual check — 1 minute

> "The visual check also surfaced three findings worth flagging.
>
> First, failure redistribution. On the basketball prompt, the extra-hand artefact in the baseline is resolved at λ=0.7 — but a duplicate basketball net appears in its place. The intervention doesn't just remove failures; it can substitute one for another. Net visual quality is better but the mechanism is more nuanced than a simple removal.
>
> Second, metric blindness to anatomical fixes. The violinist had a detached finger in the baseline; carry-over fixes it; neither LPIPS nor ArcFace catches the improvement. This reinforces the Sem-1 finding that the metric suite is blind to small articulated structures.
>
> Third, rotational subjects. On the dancer prompt, carry-over at any λ is worse than baseline. Rotational motion conflicts with a static frame-0 reference. This is the one documented limitation, and it suggests the natural follow-up: per-frame reference selection for rotational prompts."

### 6. Wrap — 30 seconds

> "Total compute cost across both semesters was around 5 to 7 euros on Vast.ai. The deliverables are two Word reports, two addendum docx files, a 9-metric evaluation pipeline, 234 generated videos with metric coverage, a 24-row annotation file, and this demo. Everything is reproducible from the codebase."

> "Happy to discuss any of the four extensions, the metric–human disagreement findings, or the proposed future work."

## Likely questions and prepared answers

**Q: Why IP-Adapter instead of the literal frame-t-to-t+1 mechanism?**

> "AnimateDiff isn't autoregressive — all 16 frames are generated in one parallel U-Net pass. The proposal's autoregressive framing has no point in the generation loop at which frame t exists but frame t+1 doesn't. IP-Adapter is the closest off-the-shelf mechanism that achieves the proposal's intent — a soft temporal memory of an early frame without retraining the base model. The design notes document the two alternatives I rejected: a two-pass autoregressive variant produces longer videos rather than improving 16-frame clips, and direct motion-module modification would require hacking AnimateDiff's internals with high risk."

**Q: Why is the Wilcoxon p-value smaller than the t-test p-value on most metrics?**

> "The per-prompt distributions of LPIPS and flow error are heavy-tailed — a few prompts are much worse than the median. The t-test assumes normality and is conservative under that distribution; Wilcoxon makes no distributional assumption and tends to give sharper p-values. Both tests agree on every metric — wherever one rejects, the other rejects — so the qualitative conclusion is the same. I report both for completeness and use Holm-Bonferroni on the more conservative test as the primary conclusion."

**Q: Could you have used more prompts?**

> "Yes. 39 prompts gives the paired tests ample power but means individual outlier prompts can sway aggregate means. The compute budget supported around 100 prompts; I chose 39 because the factorial design (3 × 3 × 2 × 2) gives a balanced battery and adding more cells would have meant either unbalancing or doubling. The Sem-1 report acknowledges this as a methodology limit."

**Q: Will this transfer to other video diffusion models?**

> "The intervention should transfer to any AnimateDiff configuration without modification. Transfer to CogVideoX or Stable Video Diffusion is more uncertain — those models have different architectures and different conditioning interfaces. This is listed as a future-work direction. The diagnostic framework, on the other hand, should transfer with minor changes — the 9 metrics are model-agnostic; only the failure taxonomy might need empirical re-fitting."

**Q: How much of this is your work versus AI-assisted?**

(Be honest. The professor will respect honesty.)

> "All the research design, methodology decisions, experiments, statistical analysis, and findings interpretation are my work. I used an AI assistant for code scaffolding (the metric pipeline, the carry-over generator, the analysis scripts) and for prose drafting of the reports. Every claim in the reports is grounded in data I generated and analysed myself."

## What to do if the professor asks for the videos

The `videos_by_prompt/` folder has all 234 videos organised by prompt. Each prompt folder contains:
- `baseline.gif` — raw AnimateDiff
- `lambda020.gif` through `lambda070.gif` — carry-over at four λ values
- `midframe_lambda050.gif` — middle-frame reference variant
- `README.txt` — the prompt text and variant guide

Show `human_dynamic_simple_001/` (basketball) for the strongest visual demonstration of the intervention working.

## Final checklist before walking into the meeting

- [ ] Demo HTML opens in browser without errors
- [ ] Both Word reports open and show full content
- [ ] Sample video `videos_by_prompt/human_dynamic_simple_001/lambda070.gif` plays
- [ ] You have read this script through once and feel comfortable with the order
- [ ] You know the answer to "why IP-Adapter not literal frame-t-to-t+1"
- [ ] You know the answer to "how much of this is AI-assisted"

Good luck.
