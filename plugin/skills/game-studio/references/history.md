# Reconstructing a real subject

Start here before modeling or revising a real subject whose identity, geometry or period matters. This applies to individual parts, complete objects, rooms, buildings and landscapes, including modern ones. A loose inspiration or an invented world does not require historical documentation. A request for reference fidelity does, even when the result is stylized.

## Start a reference team before geometry

Write one sentence naming the target, date or build, location or operator, configuration, pose, scale and purpose. Mark unknowns. Preserve the user's exclusions, budget and supplied files. A benchmark mesh sets a comparison for quality, density and performance. Confirm that its parts actually belong to this variant before borrowing any dimensions from it.

**Launch a swarm of independent research agents now.** This is the standard even when one person can build the model. Give fresh agents [reference-researcher](../../../agents/reference-researcher.md) with different assignments in the same wave. Use the available parallel slots. Queue remaining areas in waves. For a tiny correction, narrow the questions to the location and the neighbouring geometry. Reuse verified work and research the gaps. Do not commission the same search three times.

| Assignment | Question to settle |
|---|---|
| Identity and chronology | Which dated examples match the requested subject? Which earlier, later, restored or near-identical versions would mislead us? Which dimensions and markings are documented? |
| Whole form and alignment | Find usable broadside, end, oblique and high or low views. Identify fixed landmarks, real scale, perspective and silhouette. Verify both sides independently. |
| Parts and opposing evidence | Seek close views that can disprove the proposed shape. Count openings and fittings. Trace sections, joints, edges, occlusions and attachments. |
| Additional waves as relevant | Divide the remaining coverage by physical area. Include less visible sides, underside, back, roof, interiors, controls, materials, lettering and alternate operating states. Assign a separate critic to disputed parts. |

For a building, split by elevation, roof, street level and interior. For a machine, split by assemblies, operator stations and motion states. Follow up with questions the first pass failed to resolve. Give helpers a shared coordinate convention and separate outputs. The lead owns one reference index, integration, the build queue and final judgement. On a busy machine keep research parallel and heavy jobs serial, low priority and resumable. Yield to higher-priority work. Never interfere with another project.

Where delegation is unavailable or forbidden, do separate passes for the same questions, disclose the missing independent review and continue. With offline-only instructions use the supplied or local collections. Do not treat the appearance of a feature in a game or another reconstruction as primary evidence.

## Assemble the evidence before deciding the shape

1. Inspect original, correctly captioned imagery at full resolution. Prefer dated originals, maker records, public archives and measured plans. Deduplicate copies, crops and reversed images. Save source IDs, URLs or collection references, creator, date, rights, view, variant, state and image coordinates. Keep references in the project under their permitted terms. Never ship restricted photos or private material without permission.
2. Merge by feature in `features.csv`. Record **observed**, **measured**, **inferred**, **disputed** or **unknown**, the basis and units. Distinguish a requested choice from a finding. Count visible details before inferring hidden ones. Absence behind a cover is inconclusive. Separate the evidence for position, printed legend, action and travel of each control. Do not fill an illegible panel with authentic-looking claims. Preserve unresolved alternatives and list composite configurations.
3. Before building, reconcile conflicts using provenance, visible state and independent views. A different fitting may belong to a different year. Record the choice and why. Seek additional views until each important area has support or an explicit gap. Avoid quotas for photo count and triangle count as measures of accuracy.

## Make the comparison part of the build

- Set units, axes and the real datum. Fit a camera per image using spread-out fixed landmarks and independently established scale. Account for projection, focal length, offset, roll, framing, lens distortion and pose. Reserve landmarks outside the fit to expose errors. Record the camera, dimensions, crop, state, landmark coordinates, residuals and any uncertainty in a replayable file. For a poorly constrained camera show the range of plausible fits.
- Match the camera to the photo. Keep the reference intact. Use the same aspect and crop for all layers. Avoid nonuniform scaling, local warps, independent recentering or switching to orthographic for a perspective shot. Keep the camera, pose, lighting and framing fixed across revisions. If a fit changes, render **both** revisions again with the new fit.
- Export the grey model. Reopen it and use the **interactive divider now**. Sweep repeatedly over the outline, biggest cross sections, negative spaces and attachment points. Toggle overlay and inspect named details. If the whole object drifts, revisit alignment. If a local discrepancy survives another angle, repair the geometry. With a single source, constrain only what that view establishes and flag the rest. Check part counts, orientation and thickness before adding surface wear. Rebuild a stubborn section from new profiles when polishing leaves the error intact.
- Repeat on the textured and final exports. Keep previous renders. Have separate helpers inspect each area and adjacent joints against the references. Give a fresh [blind judge](../../../agents/blind-judge.md) shuffled neutral pairs with identical cameras and the reference, without dates, labels or the change list. Log location, competing explanations, correction and retest. Prioritize factual regressions over a prettier image.

## Save a reusable camera fit

For perspective photographs, [match_camera.py](../../../kits/model/match_camera.py) is an optional solver. Run it in normal Python with NumPy and SciPy. The example is synthetic. Replace every point and dimension with your own measurements.

```sh
python kits/model/match_camera.py --example > view.json
python kits/model/match_camera.py view.json -o camera.json
```

Set an approximate eye, target, up vector and lens. Supply point names, Blender world coordinates, photo pixels and either `fit` or `check`. Use a measured lens where possible. Allow `solve_lens` only with enough points spanning real depth. For a cropped photo set the optical centre explicitly. The solver assumes a rectilinear view and square pixels. A survey elevation needs its own projection.

Inspect the held-out residuals as well as the fit. A wide spread, a systematic offset or an implausible focal length calls for a new hypothesis. The error describes the fit to those landmarks, not the historical accuracy of the object. Keep the input and output together. In a Blender script, import the helper and call `match_camera.apply_blender(bpy.context.scene, camera, "camera.json")` on a free camera after reopening each export. Reuse that same output across all revisions. Supply a new filename for a new fit.

## Build and deliver the viewer

Run from a project directory with Python and Pillow. Copy [photo_compare.py](../../../tools/photo_compare.py) here if the plugin is elsewhere.

```sh
python photo_compare.py --init research
# Fill research/comparison.json and research/features.csv. Add rights-cleared images.
python photo_compare.py research/comparison.json
# Repeat after each export. Add the previous render for each reviewed change.
python photo_compare.py research/comparison.json --final
```

Open `research/compare.html` from disk. Share it early and link it at delivery. The file embeds the images and has no network dependency. Each view has an ID for links such as `compare.html#front`. Crops are [name, centre x, centre y, visible width] in fractions of the full image from top left. Use the actual export for `render`. Keep the matching earlier export in `previous`. Provide the saved fit or its project identifier under `camera`. Record what to compare under `inspect` and remaining disagreements under `differences`. The tool displays prepared layers. Camera fitting and historical judgement are human or agent work.

Use `--check` to validate inputs without writing. The final check requires a populated register, at least two distinct photographic files, different angles, a whole view, close inspection, revision evidence and attributed sources. It checks the structure and image dimensions. A reviewer must still verify independence, rights, chronology, actual camera alignment and the accuracy of each claim. When no earlier revision exists, explain why in `revision_note`. A working project viewer with the same functions is equally valid. If no true photograph survives, show the best lawful drawing, survey or other evidence under its actual kind. If only one usable view exists, or sources cannot be reproduced, present the available comparison and cite the gaps. Set `limitations` to explain exactly what is missing and run `python photo_compare.py research/comparison.json --partial` for a visibly marked, evidence-limited handoff. This mode still checks attribution, the feature register and file integrity. Extra renders, independent reviewers and crops of one picture never supply another historical angle. With no usable plate at all, deliver a linked evidence report and say that comparison remains unavailable. Never invent a second view or pass a drawing off as a photo.

Test a local copy like the user. Drag both ways, overlay, zoom and pan, tap a crop, switch revisions at a noncentral divider, and confirm the same landmark stays put. Check keyboard, touch, narrow screens, missing files, captions and source links. Retest from the extracted delivery, including offline dependencies.

## Check the working asset

- **Geometry and materials.** Reopen the actual delivery. Check dimensions, symmetry where supported, contact points, normals, coplanar layers, holes, hidden variants, packed maps and close-up texel density. Review neutral daylight, studio light and the target engine. Identify whether checks cover a parked pose, the full export or the full motion range. Report cost, changes to the mesh budget and remaining discrepancies.
- **Mechanisms and interiors when in scope.** Inventory visible and hidden stations and independently moving parts. Record parent, pivot, limits, linkage, cover, stowed and deployed states. Test rest, extremes, contact, compression, recovery, adjacent frames, simultaneous controls and reset. Verify actual motion in the exported file and player. Click representative buttons in every station and test return, latch and readout. Separate visual behavior, guessed travel and fictional damage from verified real operation.
- **Presentation when requested.** Check lighting, surroundings, scale cues, shadows, wakes and contact effects as carefully as the hero asset. For a film include calibrated real-to-model reveals where rights permit and the brief allows. Keep the uncropped interactive comparison available separately. Decode the finished film and inspect transitions and close-ups.
- **Handoff.** Include the actual model, reproducible sources, interactive comparisons, reference index, evidence register, saved camera records, tests and honest limits. Link a whole view and the specific areas under discussion. State which controls, markings, configurations and fits are inferred. Use the user's benchmark to guide evaluation. Claim parity only where evidence supports it.
