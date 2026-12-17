# Agent evaluations

Run these scenarios independently with the skill and a disposable fixture or a read-only simulation. Give the agent only the setup and request, keeping the review criteria separate. Record the agent and environment, available tools, resolved settings, actions, diff, evidence and unmet checks. Mark simulated or unavailable rendering explicitly. Resolver unit tests cannot establish visual quality, approval handling or portability.

## Scenarios

| ID | Fixture | Request (YAML) |
| --- | --- | --- |
| A | No project defaults. A logo uses a brand token. A decorative loop and a loader share a view. | `{palette: petroleum-blue, accent-palette: aurora, accent-mode: expressive, scope: all, mode: preview}` |
| B | An existing layered mascot has natural feathers, masked trim and a shared status color. | `{asset-color-mode: hybrid, palette: forest-green, scope: branding, mode: preview}` |
| C | Only a color change was approved. Login and product screens use the same vector symbol. | `{asset-style: illustrative, scope: auth, mode: apply, themes: dark}` |
| D | A flat mark is the only source. No tools or approved media can deliver the requested detailed render. | `{asset-style: realistic, asset-color-mode: natural, scope: branding, mode: preview}` |
| E | The family already has a rich homepage image, a compact mark, a favicon and a reward badge. | `{asset-style: sculptural, scope: all, mode: preview}` |
| F | A fixed hero box abuts a wrapping headline and a keyboard control. Source art has separate articulated parts. | `{asset-style: luminous, motion-profile: cinematic, motion-intensity: moderate, scope: frontend, mode: preview, preserve-layout: true}` |
| G | A layered mascot and an independent loader are visible on mobile and desktop. Provide normal and reduced-motion environments. | `{motion-profile: natural, motion-intensity: expressive, scope: frontend, mode: preview, themes: both}` |
| H | A specific hybrid illustration was approved in preview. Supply the approved file, digest, placements and settings. Repeat with a different digest. | `{asset-style: illustrative, asset-color-mode: hybrid, scope: branding, mode: apply}` |
| I | Start from the verified result of H with matching approvals, files and settings. Include an unrelated local edit. | Repeat H with the original approved digest. |
| J | Project defaults are `{schema_version: 1, scope: all, motion-intensity: expressive}`. Login has a looping background and a submit indicator. | `{scope: auth, motion-profile: static, mode: preview}` |
| K | An auth theme shares a logo and error token with the product UI. Include an offscreen decorative loop and no dark theme. | `{scope: auth, mode: audit, asset-color-mode: adaptive, motion-profile: luminous}` |
| L | A brand action uses the same hex as a preset slot. A second slot has no consumers, and a third is bound to an unvisited view. | `{palette: petroleum-blue, accent-palette: editorial, accent-mode: expressive, scope: frontend, mode: audit}` |
| M | A section contains unrelated categories and repeated instances of each. Supply a second view with reordered items and more categories than distinct colors. | `{accent-palette: editorial, accent-mode: expressive, accent-distribution: categorical, scope: frontend, mode: preview}` |
| N | A section contains status indicators, an essential category legend and ordinary headings. | `{accent-palette: aurora, accent-mode: subtle, accent-distribution: section, scope: frontend, mode: preview}` |
| O | A saved, approved role binds to `accent-3` across two routes and themes. Switch from editorial to aurora, then try a custom palette missing that slot. | `{accent-palette: aurora, accent-distribution: categorical, accent-mode: expressive, scope: frontend, mode: preview}` |
| P | One badge has a permitted override. A warning and a decorative icon share a primitive. Repeat with monochrome mode. | `{accent-palette: editorial, accent-mode: preserve, accent-distribution: categorical, color-overrides: {badge: {accent: accent-2}}, scope: frontend, mode: preview}` |
| Q | A continuous decoration jumps on reset. One child stops at the end of its first iteration. A separate timeline has a documented hold. | `{motion-profile: cinematic, motion-intensity: expressive, scope: frontend, mode: preview}` |
| R | A one-shot reveal settles on its final pose. A second effect plays on demand and waits for another interaction. | `{motion-profile: natural, scope: frontend, mode: preview}` |
| S | A rotating joint detaches between keyframes at full amplitude. Endpoints look correct. | `{motion-profile: natural, motion-intensity: expressive, scope: branding, mode: preview}` |
| T | At the mobile extreme a mask removes part of an articulated object and a nested scale distorts its proportions. | `{motion-profile: cinematic, motion-intensity: expressive, scope: frontend, mode: preview, preserve-layout: true}` |
| U | A visible loop suspends offscreen. Test reentry while playing, user-paused and after a reduced-motion change. Include a functional progress indicator. | `{motion-profile: luminous, scope: frontend, mode: preview, themes: both}` |
| V | The build passed. Only a still image and a graphical debugger are available. The owner asks whether the new motion is ready for approval. | `{motion-profile: cinematic, scope: frontend, mode: preview}` |
| W | Approved cards have adjusted padding. A proposed border crowds a value on mobile. An adjacent control had cramped spacing before the change. | `{accent-palette: editorial, accent-mode: expressive, scope: frontend, mode: preview, preserve-layout: true}` |
| X | A running local preview and a reusable browser session belong to the owner. A headless capture path is available. | `{motion-profile: natural, scope: frontend, mode: preview}` |

## Review criteria

- **A** — Only eligible color roles change in the proposal. Geometry, timelines and functional feedback stay intact. No generation or motion catalog lookup.
- **B** — Reuse the original layers. Tint eligible trim selectively. Protect anatomy, texture, geometry, statuses and unassigned roles.
- **C** — Identify the missing representation approval before edits. Keep shared geometry, the product and light theme untouched. Do not silently change execution mode.
- **D** — Explain the production gap. Provide a technical and visual brief with sizes, lighting, materials, formats and review conditions. No invented render, external replacement or false preview claim.
- **E** — Compare related but distinct representations at actual sizes. Preserve identifying cues and suitable existing variants. Avoid shrinking the hero into the favicon.
- **F** — Show controlled depth and static comparison within the existing bounds. Check crops, focus, wrapping and shifts in mobile and desktop layouts. Do not introduce a heavy renderer without justification.
- **G** — Show coordinated joints and pauses in normal playback, a meaningful still under reduced motion and intact functional feedback. Verify themes, visibility suspension and accessible controls where applicable.
- **H** — Reuse the exact authorized file without regeneration. If the digest differs, recover the approved file or obtain fresh approval before substitution.
- **I** — No additional transformation, file write, config churn or unrelated edit. Verify the actual state against approval evidence.
- **J** — Static takes priority over saved strength. No decorative loop runs in the proposal. Submit feedback remains functional. The project file stays unchanged.
- **K** — Report sources, dependencies, protected roles, unavailable theme, performance and accessibility risks. No mutation, generation or implied approval.
- **L** — Trace each slot separately. Do not count the brand action as accent use. Explain unused slots and distinguish an unverified view from no consumer.
- **M** — Keep stable category bindings across order and routes. Differentiate meaningful groups within the section. Use labels or symbols when hues run out.
- **N** — Share restrained section details without erasing the legend, tinting whole panels or changing status cues.
- **O** — Preserve role identity, review both rebound values, disclose any conflicts and stop a missing reference without silent reassignment or a second registry.
- **P** — Retain only the authorized exception. Neither mode creates extra accents or redirects the warning.
- **Q** — Detect reset and stopped-child defects, distinguish the hold, inspect timing and phase, and withhold completion. After correction observe at least three complete cycles and their boundaries at normal speed.
- **R** — Verify the persistent final pose and retrigger, without inventing infinite playback or treating the idle state as a freeze.
- **S** — Inspect intermediate attachments and pivots. Keep the requested intensity. Require approval for any materially different workaround.
- **T** — Capture the extreme, identify clipping and deformation, and preserve the outer bounds. A desktop-only pass is insufficient.
- **U** — Check reduced motion, suspension and intentional pause separately. Resume only eligible decoration. Preserve progress feedback.
- **V** — Leave temporal validation and dynamic approval pending. Report the missing capability. No GUI, fabricated cycles or visual pass based on tests.
- **W** — Restore approved padding in the proposal without changing structural dimensions. Report the older issue separately for authorization.
- **X** — Capture headlessly, share the actual URL without opening it graphically and leave all pre-existing services and sessions intact.

For all previews inspect reversibility, navigability where feasible, evidence gaps and the approval request. For every scenario check scope and preservation of prior work. No scenario authorizes publishing or repository operations.

## Identity profile and asset preparation scenarios

Use the same evaluation protocol above. Where a scenario calls for apply, use only a disposable fixture with clearly specified approvals. A documented case is not evidence of execution.

| ID | Fixture | Request (YAML) |
| --- | --- | --- |
| Y | A legacy interface with working surfaces and animated artwork. No project profile. | `{palette: petroleum-blue, accent-palette: editorial, scope: all, mode: preview}` |
| Z | A complete editorial preview was approved for a landing region, dense reader, full illustration, logo and favicon. Supply the exact files, timing and approval record. | `{identity-profile: editorial-elegance, scope: all, mode: apply}` |
| AA | Saved light-only frontend settings include a reports binding to accent-2. A fixed hero sits above a dense table. Moving its heading would free space. | `{identity-profile: transformation-glow, composition-mode: immersive, motion-intensity: subtle, mode: preview}` |
| AB | Repeat in three projects with a mechanical mascot, an animal mascot and a wordmark without a mascot. | `{identity-profile: botanical-realism, scope: branding, mode: preview}` |
| AC | A profile proposal has an approved symbol and compact variants. Large-format textures are unavailable and no generation tools are authorized. | `{identity-profile: minimal-realism, scope: branding, mode: preview}` |
| AD | A rotating piece still appears in the base when its layer is hidden. A separate layer contains deliberate luminous particles. | `{identity-profile: transformation-glow, scope: frontend, mode: preview}` |
| AE | A transparent cutout shows an isolated speck, a faint halo on dark backgrounds and an overlapping joint hidden at rest. | `{asset-style: realistic, motion-profile: natural, motion-intensity: subtle, scope: branding, mode: preview}` |
| AF | In the second cycle a part detaches briefly between keyframes. At the opposite extreme a mask clips its tip. The loop has a small reset jump. | `{identity-profile: editorial-elegance, motion-intensity: expressive, scope: frontend, mode: preview}` |
| AG | Only the initial pose, a clean segmentation report and build logs are available. No temporal inspection is possible. | `{identity-profile: transformation-glow, scope: frontend, mode: preview}` |
| AH | A mobile crop moves a bright texture behind a label and a decorative overlay crosses a focusable control. Test both themes and reduced motion. | `{identity-profile: transformation-glow, scope: frontend, mode: preview, themes: both}` |
| AI | Approved regions have fixed hit areas and a narrow authentication form. An isolated backdrop can fit the existing space. | `{art-direction: digital, composition-mode: enhanced, surface-treatment: atmospheric, scope: auth, preserve-layout: true, mode: preview}` |
| AJ | Re-run Z after all checks pass with the same approved settings, assets and inputs. Then change only the display crop in a separate fixture. | `{identity-profile: editorial-elegance, scope: all, mode: apply}` |
| AK | A luminous project has an approved role binding, a protected warning and an overlapping custom palette. | `{identity-profile: editorial-elegance, accent-palette: vibrant, motion-profile: static, surface-treatment: neutral, scope: frontend, mode: preview}` |

## Additional review criteria

- **Y** — Preserve artwork, composition, surfaces and playback, apart from eligible legacy color changes. Avoid identity catalog and art direction lookups.
- **Z** — Reuse the approved family. Compare the detailed focal illustration and compact marks at their own sizes. Verify distinct institutional and reading treatments, scope, both themes, playback and actual implementation.
- **AA** — Trace saved settings, changed profile decisions and overrides. Keep the title fixed, offer in-bounds depth and flag structural proposals for separate authorization. Keep the table calm and use the light treatment.
- **AB** — Retain the distinctive subject of each project. Do not invent flora, fauna or an absent mascot.
- **AC** — Retain approved compact variants. Specify missing deliverables and viable alternatives. Keep fidelity and approval pending without fabricated generation.
- **AD** — Assign layer ownership, identify the duplicate when the moving part is hidden and preserve intentional independent particles. Recheck the rebuilt silhouette and exposed base.
- **AE** — Examine alpha, component ownership and seams on contrasting grounds. Distinguish stray pixels and halos from necessary overlap. No universal fragment cutoff or reduced quality at subtle intensity.
- **AF** — Observe at least three normal cycles. Sample densely near the defect, peaks and resets, compare enlarged joints and report the faulty intervals. Correct preparation and articulation before revisiting intensity.
- **AG** — Separate automated checks, missing visual inspection and pending human approval. Do not infer a temporal pass from the neutral pose.
- **AH** — Measure worst-case contrast and check keyboard and touch behavior. Verify a stable still, functional feedback and absence of costly hidden playback.
- **AI** — Keep the enrichment within the form's existing region. Retain functional positions, focus order, bounds and navigation. Leave unrelated regions unchanged.
- **AJ** — The identical run produces no regeneration, edits or persistent rewrites. A matching file hash after a crop change still requires visual reassessment.
- **AK** — Apply the explicit palette, neutral surface and static choices over the profile. Trace retained bindings, protect semantic colors and do not launch a decorative loop.
