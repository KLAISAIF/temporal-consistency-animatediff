# What to Say — Slide by Slide

Two presentations, eight minutes each. Easy English. Read it once, then talk
naturally — don't memorise word for word.

Timing is shown next to each slide title. The total is around eight minutes
per deck.

---

# SEMESTER 1 — Diagnostic Framework (12 slides)

## Slide 1 — Title  (~20 seconds)

"Good morning. My name is Klai Saif, and this is my Semester 1 report for the
MSc Research Activity. The project is about temporal consistency in
AnimateDiff, which is an open-source tool for making short videos from text.
In Semester 1, my goal was to study what goes wrong in these videos and to
build a way to measure it. Let me explain."

(pause, click to next slide)

## Slide 2 — The Problem  (~45 seconds)

"AnimateDiff can make 16-frame video clips from a text prompt. The single
frames usually look nice, but across the frames, things break. A face slowly
changes. A horse loses a leg. A basketball player has three hands. These are
not rare cases — they happen most of the time.

Before we can fix this problem, we have to measure it properly. So Semester 1
had three smaller goals: first, use enough different ways to measure the
videos. Second, sort the failures into clear categories. And third, check that
the automatic measurements agree with what a human sees.

You can see at the bottom that another paper called AnimateZero also tries to
fix the same failures, but they do it by changing AnimateDiff itself. My work
characterises the failures first; Semester 2 will then propose a different
fix that does not need to change the model."

## Slide 3 — Methodology  (~40 seconds)

"The project has three layers. Layer 1 is the baseline: I generated videos
with AnimateDiff and scored them with nine different metrics. Layer 2 is the
taxonomy: I watched videos by hand and put each failure into a category.
Layer 3 is the fix, which is Semester 2 — I will mention it at the end.

In this Semester 1 report I cover Layers 1 and 2. Together they give a clear
picture of what AnimateDiff gets right and what it gets wrong."

## Slide 4 — Prompt Battery  (~40 seconds)

"To test the model fairly, I made a balanced set of 39 prompts. They mix
three things: three subject types — human, animal, scene — three motion
types — static, smooth camera, dynamic action — and two writing styles,
simple and detailed. That gives 36 prompts in a clean balanced design, plus
3 pilot prompts that I used at the beginning to test the pipeline.

The seeds are fixed so the experiments can be repeated. The same 39 prompts
are reused in Semester 2."

## Slide 5 — The 9 Metrics  (~50 seconds)

"I evaluated each video on five different aspects.

For pixel-level changes, I use SSIM and LPIPS — both checked frame-to-frame
and against the first frame.

For meaning, I use CLIP, which is a model that turns images and text into
numbers in the same meaning space. I use it three ways: to check each frame
against the prompt, to check next-frame similarity, and to check long-term
drift from the first frame.

For motion smoothness, I use optical flow.

And for faces specifically, I use ArcFace.

That makes nine metrics in total — five from the proposal plus four I added
after the pilot showed gaps in the original set."

## Slide 6 — The 6 Failure Categories  (~45 seconds)

"After I had the scores, I watched the worst videos by hand and sorted the
failures into six categories.

The first three are clearly broken: Structural Deformation when limbs morph,
Object or Identity Drift when features shift, and Extra Limb Hallucination —
the famous third hand on the basketball player.

The next two are softer cases: Prompt Under-Motion when the model produces
a still video despite asking for motion, and Texture Flicker.

The sixth is special — Metric–Human Disagreement. That's when the numbers say
the video is broken but a person sees no problem, or the opposite. This was
my biggest single finding.

I also documented four recurring sub-patterns that appear inside these
categories. Let me show you the two most interesting cases."

## Slide 7 — Key Finding 1: The Mountain Pan  (~50 seconds)

"This is the video that pixel metrics rated as the worst in the whole
dataset. The prompt was 'a slow camera pan across a mountain landscape'. The
numbers are terrible: SSIM 0.18, flow error 28.8, all the lowest possible
scores.

But when you watch the video, it looks completely fine. The camera just pans
smoothly across mountains. Nothing breaks.

The CLIP-anchor metric, which measures meaning, sits at 0.98 — almost
perfect. So CLIP agrees with the human.

The reason is simple. Pixel metrics compare images at fixed positions, so a
global camera pan looks to them like every pixel changed. CLIP works in a
meaning space that doesn't care about position, so it correctly says: 'this
is still the same mountain'.

So the rule I propose is: always report CLIP-anchor alongside pixel metrics
for smooth camera prompts. That's a methodology contribution, not just a
result."

## Slide 8 — Key Finding 2: The Basketball  (~50 seconds)

"This is the opposite case. The video shows a basketball player with a third
hand and a duplicate basketball — clearly broken. But the pixel metrics rate
it as stable: SSIM around 0.86, LPIPS low, flow normal. The numbers say
nothing is wrong.

The only metric that caught it was ArcFace, the face-identity score. It went
all the way down to 0.25. And the face detector failed in 10 out of 16
frames, which is itself a quality signal.

The reason is that the third hand is small compared to the whole frame, so
pixel metrics average it out. ArcFace looks at the face only, so when the
face is messed up the score collapses.

The rule: for human-subject prompts, always report ArcFace and its detection
rate alongside the pixel metrics. Otherwise you miss the worst failures."

## Slide 9 — Four Sub-Patterns  (~40 seconds)

"During annotation I noticed four small patterns that appear again and again.

First, leg–tail confusion. I saw it in two different animal prompts: a bird
and a horse. The model loses the distinction between a back leg and a tail.

Second, material drift. On the coffee-pouring prompt, the dark coffee turns
into clear water in mid-air while the cup still shows coffee.

Third, anatomical micro-failures. Missing fingers, morphing beaks. These are
too small for any of my metrics to catch — a real blind spot.

Fourth, zoom inflates ArcFace and LPIPS. When the camera zooms in, the
identity-preservation score drops even though the subject is the same. This
matters for Semester 2."

## Slide 10 — Aggregate Results  (~35 seconds)

"This table summarises the metric means by motion category. Smooth camera
motion is the worst on every pixel metric — SSIM, LPIPS, and flow error all
rated worst. But CLIP-anchor stays near 0.97 for all three categories.

That's the metric–human disagreement at scale: pixel metrics over-react to
camera motion, but the meaning of the scene stays stable, and so does the
human judgment."

## Slide 11 — Deliverables  (~30 seconds)

"Here is what Sem 1 produces: the prompt battery, the metric pipeline, the
per-video scores, the failure taxonomy, the manual annotations, and the
report itself. Everything is reusable code and structured data.

Semester 2 inherits the same prompt battery and the same metric script — so
the comparison there is paired and on identical metrics, which is what makes
the statistics valid."

## Slide 12 — Summary  (~25 seconds)

"So in summary: nine metrics covering five different aspects, six failure
categories with four sub-patterns mapped to specific metric signatures, and
two classes of metric–human disagreement that we now know how to resolve.

This framework is the foundation for the intervention I built in Semester 2.
Thank you — I'm happy to take questions."

---

# SEMESTER 2 — Intervention (14 slides)

## Slide 1 — Title  (~20 seconds)

"Good morning. My name is Klai Saif. In Semester 1 I built a way to measure
where AnimateDiff fails. In Semester 2 I built a way to fix some of those
failures, without changing the model itself. The headline numbers are at the
bottom of this slide: perceptual drift down 36 percent, face identity up 24
percent, motion smoothness up by almost half. Let me walk you through how I
got there."

## Slide 2 — Recap and Question  (~40 seconds)

"Quick recap. Semester 1 showed that AnimateDiff fails in characterisable
ways. The failures are predictable from the prompt category. I have a
9-metric framework that can detect whether any intervention really works.

Semester 2 asks a very specific question: can I fix these failures without
retraining anything? No new model training, no new fine-tuning. Just a
small change at inference time — that is, when the model is being used to
make a video.

The proposal asked for a lightweight, inference-time approach, and I am going
to show you that I delivered exactly that."

## Slide 3 — The Mechanism  (~50 seconds)

"Here is how the fix works. First, I generate the baseline video as in
Semester 1. Then I take frame zero of that video and save it as a small
reference image. I feed that image to a tool called IP-Adapter, which is a
small pre-trained module that turns an image into a soft prompt for the
diffusion model. The model then re-generates the same prompt with the same
random seed, but with the reference image acting as a visual anchor for
every frame.

The result is a new 16-frame video that looks more like its own first frame.
Faces stay the same. Structures hold together better.

Three key properties: no AnimateDiff weights are touched. No IP-Adapter
training. The strength of the carry-over is controlled by one number called
lambda, between zero and one. And the comparison is paired — same prompt,
same seed, only IP-Adapter is added."

## Slide 4 — Deviation from the Proposal  (~40 seconds)

"I have to be honest about one thing. The proposal said inject frame-t
features into frame-t+1. But AnimateDiff does not work that way. All 16
frames are generated in one parallel pass — there is no moment when frame
t exists and frame t+1 doesn't.

So I adapted the idea. Instead of frame-to-next-frame injection, I use frame
zero as a global anchor for all 16 frames via IP-Adapter. Same intent — a
soft visual memory of an early frame, no retraining — but in a way that
AnimateDiff actually supports.

This deviation is documented in the report and the addendum. It is defensible
because the goal of the original idea is preserved."

## Slide 5 — Comparison to AnimateZero  (~35 seconds)

"The closest related work is AnimateZero. They target the same problem —
first-frame appearance drift — but they take the opposite path. They modify
AnimateDiff's temporal attention module directly. My approach does not touch
AnimateDiff at all; I attach IP-Adapter as an external plug-in.

Neither approach is strictly better. They sit at different points on a
trade-off curve between mechanistic control and intervention simplicity. My
approach is the strictly inference-time variant that the proposal asked for."

## Slide 6 — Main Result  (~50 seconds)

"And here is the main result. I generated 78 carry-over videos — 39 prompts
times two lambda values — and compared them to the Semester 1 baseline using
paired statistical tests with the Holm-Bonferroni correction at family-wise
alpha 0.05.

Both pre-specified primary endpoints passed. LPIPS anchor improved by 28
percent at lambda 0.5, p-value 1.2 times 10 to the minus 5. ArcFace identity
improved by 17 percent, p-value 8.6 times 10 to the minus 3. Optical flow
improved by 44 percent.

Seven out of nine metrics improved significantly. Only one metric — CLIP
prompt similarity — went slightly the wrong way, by 1.4 percent. That is the
expected IP-Adapter trade-off: when you push the image, you slightly weaken
the text prompt. The size is small and it is not statistically significant."

## Slide 7 — Extension E1: RAFT  (~30 seconds)

"To make the result more solid, I ran four pre-registered extensions. The
first replaces the older Farneback optical flow with the modern RAFT
estimator that the proposal originally specified.

Spearman correlation between the two estimators is 0.98 on the baseline
videos. And carry-over flow under RAFT improves by 46 percent — same finding,
better estimator. So the conclusion does not depend on the estimator
choice."

## Slide 8 — Extension E2: Lambda Sweep  (~40 seconds)

"The second extension tests how the result depends on the lambda value. I
added two more lambdas, 0.2 and 0.7, on top of the original 0.3 and 0.5.

All three primary metrics improve smoothly across the range. No peak. The
strongest result is at lambda 0.7, where ArcFace gain rises to plus 24
percent and LPIPS gain to minus 36 percent.

Before locking lambda 0.7 as the operating point I did a visual check on
seven representative videos. Motion was preserved on every dynamic prompt —
no freezing. So lambda 0.7 is the new operating point."

## Slide 9 — Extension E3: Middle-Frame Reference  (~30 seconds)

"The third extension asks: would the middle frame, frame 8, work better than
frame 0 as the reference?

The answer is no. Neither primary endpoint improves at a significant level
under Holm correction. Frame 0 stays as the default. This is a defensible
null result — it confirms I'm not missing an easy improvement by using the
first frame."

## Slide 10 — Extension E4: Failure-Targeted  (~50 seconds)

"The fourth extension is the strongest result of the project. I used the
Semester 1 taxonomy to predict which prompts would benefit most from carry-
over. The predicted-bad set contains prompts whose baseline scores are below
median or which were annotated as severely broken.

Then I compared the actual carry-over improvement on the two sets.

Predicted-bad prompts get 3.4 times larger LPIPS improvement than predicted-
good ones. 1.7 times bigger ArcFace improvement. Three times bigger flow
improvement.

So the Semester 1 framework is not just descriptive — it operationally
predicts where the Semester 2 intervention will help most. This is the
strongest integration between the two semesters."

## Slide 11 — Three Visual-Check Findings  (~40 seconds)

"Three findings from watching the videos.

One. On the basketball case, carry-over removes the third hand but a
duplicate basketball net appears in its place. So the fix substitutes one
failure for another. Net visual quality is better, but the mechanism is
more nuanced than pure removal.

Two. On the violinist, carry-over fixes a detached-finger artefact that
appeared in the baseline. But no metric catches the improvement — this is
exactly the metric blind spot I documented in Semester 1.

Three. The dancer is the one prompt where carry-over makes things worse than
baseline. Rotational motion fights with the static reference frame. This is
a documented limitation and the natural future-work direction."

## Slide 12 — Project Integration  (~30 seconds)

"This picture summarises why the two semesters are one project, not two.
Semester 1 diagnoses. Semester 2 intervenes. Extension E4 proves the
diagnostic predicts where the intervention helps most.

The natural framing for any defence is: a diagnostic-and-repair framework
for AnimateDiff temporal consistency. Each semester is half of the same
contribution."

## Slide 13 — Deliverables and Future Work  (~30 seconds)

"What I delivered: the carry-over generator, all the videos, all the
metrics, the four extensions with pre-registered criteria, two reports, two
addendums, and this demo. Total compute cost across both semesters was
around 5 to 7 euros on Vast.ai.

What's next: per-frame reference selection for rotational subjects, a DINO
encoder variant, a cross-model port to CogVideoX, and extending the lambda
sweep to find the actual peak."

## Slide 14 — Summary  (~25 seconds)

"To close. LPIPS anchor minus 36. ArcFace plus 24. RAFT flow minus 46.
Failure-targeted effect ratio 3.4 times. All pre-registered primary
endpoints met under the correct statistical correction. The project is
complete and about ten weeks ahead of the proposed timeline.

Thank you. I am happy to take questions."

---

# Tips for the actual talk

- **Look up between sentences**, not down at your notes the whole time.
- **Slow down on the numbers**. Say "minus thirty-six percent" rather than
  rushing past it.
- **Don't read every word on the slide**. The audience can read for
  themselves. Use the slide as your prompt and add the meaning out loud.
- **If you forget where you are, say** "Let me move on" and click forward —
  don't apologise.
- **Common questions to prepare for**:
  - "Did you train anything?" → No. Every weight is pre-trained.
  - "Why IP-Adapter and not the literal frame-t-to-t+1?" → AnimateDiff is
    not autoregressive; all frames are generated in parallel.
  - "How does it differ from AnimateZero?" → They modify the architecture;
    I attach a plug-in.
  - "How much was AI-assisted?" → All research design, methodology,
    statistics, findings are mine. AI helped with code scaffolding and
    prose drafting. Every claim is grounded in data I generated.

Good luck.
