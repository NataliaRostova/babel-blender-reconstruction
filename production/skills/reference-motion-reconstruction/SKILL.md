---
name: reference-motion-reconstruction
description: Reconstruct a supplied motion-design reference as an editable scene with traceable assets, timing, camera animation, compositing, and visual acceptance. Use for video-to-editable-project work, preserving the user's chosen fidelity priorities.
---

# Reference motion reconstruction

Start from the user's accepted reconstruction model and fidelity priorities. A newly accepted approximation overrides earlier demands for uniform pixel accuracy; record what can vary and what must stay visually consistent.

Keep three representations distinct: observed screen evidence, an adopted reconstruction model, and a tested render. A camera path or source framerate inferred from video is not the original authoring data. Store frame index convention, time mapping, image coordinate convention, units, and measurement uncertainty with evidence.

Use a small project-local node/edge graph linking reference ranges, assets, scene objects, editable parameters, renders, and acceptance checks. Keep project facts in the project, reusable workflow here. Every validation result needs an actual output or UI observation.

For composited illustrations, preserve the source artwork's color and shared UV coordinates. Separate image content, shard boundaries, front/back material behavior, local shard animation, and global scene motion. Keep editable text sources when a transition requires a regenerated precomposition texture.

For three-dimensional motion, first validate silhouette, perspective, direction changes, occlusion, and timing with simple geometry. Then add material, lighting, depth of field, motion blur, and secondary particles. Fixed seeds and keyed transforms make direct frame rendering reproducible.

Preserve original assets. Save derived assets separately and document their provenance and editable limits. Do not use the entire reference video as the final scene texture and describe it as reconstructed. A flattened illustration may remain an explicitly labeled source asset; scene geometry and animation should remain independently editable.

Lock only dependencies actually used. Inspect downloaded code before execution. Keep scene construction and render automation re-runnable. Test saving and reopening the project, relative asset resolution, and one meaningful edit.

Align output and reference in time, frame dimensions, crop, and color before measuring differences. Review key transitions frame by frame and the entire sequence at normal speed. Numerical similarity is diagnostic; it does not replace viewing the animation or verifying editing in the target application.

If computer use is requested, use the available computer-use skill to operate the actual application. Record what was actually inspected and changed. Report unresolved visual or editing limits alongside the artifact, without claiming unperformed checks.
