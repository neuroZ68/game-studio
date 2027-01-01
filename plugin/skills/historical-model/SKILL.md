---
name: historical-model
description: Build, revise, inspect or present an accurate 3D model of a real subject, past or present. Use for historical reconstruction, replicas, matching a named variant or date, checking photographs against geometry and correcting a real-world detail. Covers standalone models and assets inside games or films. Starts parallel reference research and delivers an interactive, camera-matched photo comparison with clearly labeled partial evidence where necessary.
---

# Historical and real-world models

Run this workflow even for a single object or a small correction. The user's brief decides the target and scope. Use the [model guide](../game-studio/references/models.md) for construction and the [historical workflow](../game-studio/references/history.md) for the following steps.

1. Before drawing or changing geometry, pin down the identity, date, configuration, pose and requested views. Dispatch multiple independent `reference-researcher` agents in parallel. Split the work by variant, physical area and viewing direction. Give each helper [the role](../../agents/reference-researcher.md) and a different evidence question. Run further waves for gaps. Reconcile their photographs and disagreements in one evidence register.
2. Match cameras to real photographs, save the fits and compare the first exported blockout interactively. Count parts on both sides, check silhouettes from multiple angles and inspect the areas being changed at full size. Fix the largest factual errors first. Reopen the export and repeat after each pass.
3. Send different sections back to independent reviewers. Give a fresh `blind-judge` shuffled, unlabelled pairs at identical cameras. Recheck the assembled result in its intended viewer.
4. Include a working offline **interactive photo comparison** in the handoff. Link whole views and named crops, sources, deviations and uncertain details. Preserve framing and divider when switching revisions. Use [photo_compare.py](../../tools/photo_compare.py) or the project's equivalent. Open and exercise the delivered file.

If delegation is unavailable, cover the assignments separately and say which checks lacked independent review. If photographic evidence is unavailable, follow the documented fallback and state what is unverified. Respect user restrictions on research, resources and deliverables.
