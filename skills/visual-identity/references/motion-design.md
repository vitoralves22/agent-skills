# Decorative motion

Identify each animation's purpose, trigger, owner, dependencies, rest pose and consumers. Separate decoration from loading indicators, interaction feedback and transitions needed for comprehension. If one timeline combines them, isolate the decorative part or report the conflict. Never disable all animations globally.

## Resolve intent

Use [motion profiles](../assets/motion-profiles.yaml) by profile ID and intensity (schema 1). Graphic style and movement are independent. Glowing artwork can be static and a moving light does not authorize redesigning its subject.

- `preserve` retains existing motion. An explicit intensity only tunes existing decoration. Leave a still subject still.
- `static` removes continuous decorative motion at every intensity. Retain the requested intensity as an inactive preference (`effective_intensity: null` in profile output). Show a meaningful still without running a hidden loop.
- `natural` favors plausible joints, small variations, easing and pauses. `cinematic` favors composition, depth and controlled transitions. `luminous` uses restrained light, trails or particles without obscuring content.
- Intensity `preserve` retains existing strength. For a new moving profile without a baseline, propose a restrained starting point for approval and disclose it. Never invent a saved intensity. Scale subtle, moderate or expressive behavior to the available space, reading task and device. Reduced motion and safety take priority.

## Playback and completion

Identify the intended behavior from the project and approved proposal before diagnosing a stopped frame. Profiles describe movement quality and do not imply infinite repetition.

| Behavior | Expected behavior and failure checks |
| --- | --- |
| Continuous | Match the outgoing pose, velocity and direction to the next iteration, accounting for alternate direction. Check every moving layer for jumps, freezes and drift. |
| One-shot | Reach the intended stable final pose or deliberate return to rest. Verify it persists after playback ends. Do not add an automatic loop. |
| Event-triggered | Check the actual trigger, completion, interruption and retrigger behavior. Waiting for an event is legitimate. |
| Intentional hold | Identify where the hold begins, how long it lasts or what releases it. Preserve intentional pauses and verify resumption. |
| Static | Verify a meaningful fixed pose and no continuous decorative playback. |

For a suspected freeze, check reduced motion, user pause, visibility and intentional holds first. Compare actual playback time and pose just before, at and after the expected boundary. Inspect duration, delay, easing, iteration count, direction, fill mode, playback state and equivalent scheduler or media settings together. Look for an ended child timeline, a held final frame, a missed restart or cumulative phase drift. Distinguish a moving clock with identical frames from a suspended clock. Confirm the underlying cause before changing timing.

## Articulate the subject

At every intensity require [prepared layers](brand-assets.md#prepare-articulated-assets) verified free of base residuals, incomplete masks and unintended disconnected structural islands before articulation. Nest dependent extremities inside their parent's transform chain so secondary parts automatically follow parent translation, rotation and scale; avoid animating coupled parts as independent siblings that separate between keyframes.

Verify [asset integrity](brand-assets.md#articulated-asset-integrity) across the entire playback with [the asset validator](../scripts/validate_asset.py) (`python3 scripts/validate_asset.py rig.json --cycles 3 --zoom-dir /tmp/inspect`) where a compatible raster rig exists, together with live visual review. For SVG, CSS or Canvas animations without a compatible raster rig, gather playback evidence directly from the real renderer and report the limitations—never fabricate a synthetic rig just to approve motion. Check both kinematic attachment and warped raster joint contact at rest, sub-keyframe intermediates, maximum amplitudes and cycle boundaries across at least three complete post-delay cycles. Inspect magnified (`--zoom-dir`) joint, seam and vacated-base crops for stationary remnants, detached tips, seam gaps, dynamic clipping, ended child loops, phase drift, reset jumps and proportion distortion. Compare suspected islands against declared `decorative` layers or regions before acting.

Coordinate primary motion, delayed secondary follow-through and settling. Keep perspective, depth order, highlights and shadows consistent as parts turn. Design smooth loop boundaries in both pose and velocity, allowing quiet intervals. Moving or scaling a flat image as a whole cannot establish realistic articulation.

Where compatible, combine transparent raster layers with CSS transforms or equivalent native facilities. Consider existing vector groups, sprite sequences, timelines, 3D rigs or optimized media when required by the view. Choose from measured quality, architecture, runtime cost and existing dependencies. Justify any heavy library or new renderer with a demonstrated need and approval.

## Quality at the requested intensity

`expressive` allows greater presence within stability, readability, accessibility and performance constraints. Prefer a coherent gesture to additional effects. When a defect is detected, repair its root cause—layer cleanup, mask coverage, transform hierarchy, pivot alignment, joint overlap, clip margin or cycle synchronization—within the approved style, profile and intensity, then re-run both [automated asset validation](../scripts/validate_asset.py) and [temporal validation](validation.md#temporal-validation) before approving. If quality remains inadequate, explain why and propose a stable alternative for approval. Never silently reduce intensity, degrade detail or clip away parts to hide defects.

## Verify behavior

Reserve the same bounds for loading, rest, playback and reduced motion. Test [accessibility](accessibility.md#artwork-and-motion) and [performance](validation.md#artwork-and-playback) in every requested theme. Stop offscreen work where feasible, avoid duplicate loops on return and release resources when the view closes. Compare against approved trajectories, timing and stills before changing anything on a repeat run.
