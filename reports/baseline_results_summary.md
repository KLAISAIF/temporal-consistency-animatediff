# Baseline Results Summary

## What Was Completed

- Generated 36 baseline AnimateDiff videos using the full prompt battery.
- Generated 3 pilot videos.
- Computed automatic metrics for all 39 videos.
- Downloaded all videos and metrics into the local project folder.
- Started human-vs-automatic validation on selected failure cases.

## Main Result

Automatic metrics identify smooth camera motion and animal motion as the most unstable categories. Manual inspection confirms many animal failures, especially body-part morphing and inconsistent object structure. However, manual inspection also shows that the metrics can overstate instability in some smooth scene videos and miss cases where a video is too static for the requested prompt.

## Selected Failure Types Observed

| Failure type | Example |
|---|---|
| Structural Deformation | Dog legs morphing/disappearing; horse head misplaced; bird legs morphing into tail |
| Object/Identity Drift | Horse tail absent at first and present later; animal head/face changes |
| Extra Limb/Object Hallucination | Basketball player gains a third hand; extra basketball appears near basket |
| Texture/Local Artifact | Strange circular water artifacts in beach scene |
| Prompt Under-Motion | Human speaking/zoom prompt produces mostly still face |
| Metric-Human Disagreement | Some smooth scene videos score poorly but look mostly coherent to human inspection |

## Short Conclusion

The baseline supports the research direction. Temporal inconsistency is not uniform: foreground subjects, especially animals, show structural deformation during motion, while backgrounds are often plausible and static. Automatic metrics are useful for ranking failure candidates, but manual validation is necessary to interpret what kind of failure actually occurred.
