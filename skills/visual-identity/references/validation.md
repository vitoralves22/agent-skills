# Visual validation

Use only the sections relevant to the affected surfaces. Collect baseline evidence before proposing or applying changes. In audit, inspect read-only and keep findings in the response.

## Browser automation

Default to headless execution for inspection, screenshots, sequences and recordings. Never open a window, use headed mode or start a graphical debugger without explicit authorization. Reuse a suitable browser instance when safe, isolating review state. Close only resources started by this automation. Leave existing services and sessions running. If a required capability is unavailable headlessly, document the gap and leave the check pending.

## Preview

Use the project's accepted review surface. Provide a reversible, navigable comparison whenever feasible, using isolated review artifacts or permitted in-memory overrides. Share the actual preview URL for manual opening when available. State any lifetime or access limitations. Restore overrides after review. Leave application files, persisted preferences, credentials and real user data untouched.

For complete profiles, show the resolved palette, art direction and interface guidance (`ui` typography, actions, cards/categories, active navigation, icons, surfaces and forms) in context. Compare the proposed asset family, focal hierarchy, composition and surface treatments across representative institutional and functional regions that exist in scope. Provide desktop and mobile evidence by theme, evaluable animation where applicable, and explicit gaps. A palette table alone cannot demonstrate the direction.

When a request explicitly asks for multiple previews or profile comparisons, treat all variants as one single comparison: isolate each variant from the exact same baseline state (no bleed across variants), compare them consistently, and ask for evaluation only once at the end. Do not introduce a new mode, required parameter or separate renderer.

Show the proposed [accent associations and coverage](accent-colors.md#trace-accent-coverage) when relevant, including unused colors, and evidence of affected surfaces. Identify the exact variants, timeline and behavior under review. For changed motion provide an evaluable dynamic preview or recording alongside the static comparison. Approval of stills covers appearance alone. If rendering is unavailable, provide the mappings or asset brief, specify missing evidence and keep dynamic approval pending. Request approval for the reviewable proposal and stop.

## Surface and layout checks

Compare the same content, viewport and state before and after. Cover mobile and desktop where applicable, in each requested theme. Use an untargeted theme as an unchanged control. Flag absent themes. Include a primary action, focus and feedback states for interactive surfaces. Check hierarchy, clipping, reflow and new scrollbars.

Compare bounds, padding, alignment, icon-to-value and edge distances, overlaps, wrapping, hit areas, breakpoints and navigation across related components. Check approved refinements at narrow widths and with representative long content. With `preserve-layout: true`, retain outer structure, external dimensions, navigation, reading/interaction order, touch targets, content and flows; complete identity profiles may still apply compatible surface finishes, typographic variations and internal visual refinements that fit within approved bounds, while color-only calls retain existing typography and finishes. Fix regressions caused by the transformation within the authorized change, restoring the baseline. Report pre-existing issues separately and seek specific authorization before changing layout. A new visual treatment grants no redesign permission.

## Artwork and playback

For affected assets compare placement, silhouette, dimensions, aspect ratio, crop, transparency and legibility at actual sizes. Verify format, responsive source selection, loading priority, cache reuse and transfer cost. Check that small or static views avoid unnecessary heavy assets.

Compare mobile and desktop frame delivery, rendering cost, memory and loading against the baseline and project budgets. Evaluate lighter alternatives before adding 3D renderers, animation libraries or large videos. Record actual devices or emulation and any measurement gaps. Avoid universal byte or duration limits.

## Temporal validation

Required whenever motion or an animated asset changes, in preview and again after implementation. Use the [intended playback behavior](motion-design.md#playback-and-completion) as the expected result.

1. Observe normal playback in the actual renderer for requested themes and device contexts. Capture a time-stamped sequence or short recording where possible. For continuous motion watch **at least three complete cycles**, including the transition into the next cycle. Count completed cycles per condition and note any stall time. For a one-shot, observe the final state after completion. Exercise triggers and retriggers where applicable.
2. Inspect initial, final and intermediate poses, maximum amplitudes, resumption and frames immediately before, at and after cycle boundaries. Increase sampling density around rapid changes, occlusions, joint reversals and previously defective intervals to expose transient failures. Use time controls or frame stepping when available to supplement normal-speed observation. Check [articulated connections](brand-assets.md#articulated-asset-integrity), phase synchronization, continuity, clipping, deformation, fluency and layout stability, including on later cycles.
3. Test intentional pauses and releases, offscreen suspension and return, user controls and [reduced motion](accessibility.md#artwork-and-motion) where applicable. Verify the static fallback and functional feedback. Record why playback stopped in each condition.
4. Run [the asset integrity validator](../scripts/validate_asset.py) with `--zoom-dir` (using the rig manifest JSON or quick `--base`/`--moving`/`--decorative` flags) to check base residuals, disconnected structural components, mask leakage/completeness, dynamic clipping, kinematic and raster joint contact across ≥ 3 post-delay cycles, and cycle wrap continuity. Note that quick mode without timelines evaluates static layer preparation only (`motion_evaluated: false`) and never certifies playback. For SVG, CSS or Canvas animations without a compatible raster rig, rely on real renderer playback evidence and document the limitations rather than fabricating a synthetic rig to pass checks. Inspect the generated exposed base, extreme composites and magnified (`6x`+) crops around every joint, seam, cutout and defect alongside time-indexed rendered frames or recordings. Repair any detected defect and re-run validation until all defects clear.
5. Distinguish automated checks, magnified crop and live visual inspection by the agent, human approval and unavailable or pending validation. A failing automated integrity check blocks approval until repaired and re-verified; a passing automated check, build, unit test, isolated screenshot or sampled clock supports—but cannot replace—rendered playback inspection. If observation is incomplete, report exactly what was observed and why the remaining checks are pending. Never mark animation complete with critical defects or required validation outstanding.

## After implementation

1. Review the diff against approved decisions and the baseline. Verify exact asset identities, approved motion, protected statuses and shared consumers outside scope. If fixing a defect would materially change the approved proposal, present that decision for fresh approval before proceeding.
2. Run applicable project checks, targeted tests and the production build. Exercise affected flows and shared components with keyboard and touch. Recheck loading and failure states.
3. Repeat relevant surface, coverage, accessibility, asset and temporal checks on the running implementation. Compare with the baseline and any approved preview. Investigate unexpected differences.
4. Reconcile the resulting state with the same request without writing. Check for remaining differences, unnecessary regeneration or rewritten settings. Leave implementation pending for known critical defects, introduced regressions or incomplete mandatory checks.

## Validation report

For a simple change, report just the relevant choices, evidence and gaps. Use the following sections for broader work. Omit inapplicable details. Mark each relevant check **passed**, **failed**, **not run** or **unavailable**. Identify gaps, pending decisions and the evidence source. Separate light and dark results and distinguish baseline, proposed and applied states. Never infer a pass from missing evidence.

| Section | Include |
| --- | --- |
| Effective configuration | Active identity profile, direction, composition and surfaces where applicable, brand and accent palettes, accent mode and distribution, asset style and color mode, motion profile and intensity, scope, themes, mode, layout constraint and relevant sources or overrides. |
| Accent coverage | One row per active slot with original and resolved pairs, role, consumer, rendered evidence by theme, derived values and contrast. Explain unused slots and flag unverified consumers. |
| Graphic and motion integrity | Affected variants and joints checked, playback type, cycles observed or final state, continuity, pause/resume, reduced motion, layout, accessibility, performance, defects and pending checks. |
| Operational result | Changed files, tests and outcomes, evidence locations or preview URL, limitations and decisions awaiting approval. Separate automation, agent inspection and user review. |
