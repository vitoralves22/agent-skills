# Contextual art direction

Use this guidance when a resolved identity profile, art direction, composition or surface treatment is active. Use only the selected [catalog entry](../assets/identity-profiles.yaml) or the resolver's `profiles.identity` guidance. A profile supplies eleven coordinated decisions. Explicit settings and approved project constraints take priority over suggestions in its prose. Apply only to existing roles inside the requested scope and themes.

## Separate the controls

- The brand palette and accent settings govern UI color assignments. A profile's `art_colors` are references for eligible imagery and lighting only — never convert them into global UI tokens, count them as resolved accent slots, or replace status tokens with them. When a profile defines an explicit theme-scoped `action_colors` role (for example, `transformation-glow`'s peach fill with dark ink), apply it strictly to the primary action role per theme after measuring contrast on the final background and respecting explicit overrides or palette changes. When `accent-1` repeats the brand primary pair, do not count it as a second visually distinct accent color. When a palette changes, adapt the visual intent to the effective palette.
- A complete profile's `ui` section guides typography and hierarchy, primary and secondary actions, cards and categories, active navigation, icons, and surfaces and forms using existing project roles, per-theme tokens and the project's design system while protecting sustained reading, semantic statuses, focus and contrast.
- Asset style governs representation. Asset color mode governs eligible color regions. Art direction guides atmosphere, materials, lighting, textures and image treatment within those limits. Motion remains independent. A luminous direction with static motion can use a fixed reflection.
- Each `preserve` keeps that dimension's current behavior. A standalone direction cannot change the palette, redraw a symbol, add movement, rearrange regions or replace a surface treatment. Enrich only independently enabled dimensions. With no suitable consumer, report the constraint.

| Art direction | Interpret at the scale of the existing subject |
| --- | --- |
| `editorial` | Frame a clear focal point using soft directional light, plausible materials, coherent shadows and negative space that respects typography. |
| `botanical` | Use organic contours, natural texture and filtered light. Draw environmental motifs only from the project. |
| `luminous` | Model volume through selective iridescence, reflections and controlled falloff. Keep contours clear at peak brightness. |
| `minimal` | Favor recognizable silhouettes, natural light and restrained detail. Leave quiet space around content. |
| `digital` | Use precise geometry, grids or faceted light to support the subject. Avoid interference patterns and unnecessary particle density. |
| `sculptural` | Establish material weight with consistent highlights, occlusion, contact shadows and a coherent viewing angle. |

## Composition and surfaces

`composition-mode: preserve` keeps existing framing and elements. `enhanced` can add depth, lighting, image treatment or noninteractive environmental elements inside existing regions. `immersive` can integrate the subject more strongly with its surroundings through coordinated layers, perspective and lighting. Neither mode grants layout permissions.

`surface-treatment: preserve` keeps current surfaces and existing color behavior. `neutral` favors quiet functional planes. `tinted` derives tonal surfaces from eligible tokens within accent-mode limits. `atmospheric` allows localized gradients, light, depth or texture where the role supports them. With preserved composition, change only the finish of the existing surface. With preserved surfaces, concentrate enrichment inside eligible artwork.

With a complete identity profile (or active art, composition or surface choices) and `preserve-layout: true`, compatible surface finishes, compatible typographic hierarchy/variations, borders, dividers, icon/card treatments and internal visual refinements may be applied when they fit cleanly within existing bounds. Keep outer structure, external dimensions, functional positions, reading and interaction order, navigation, touch targets, content and user flows intact. Simple palette-only calls remain strictly color-only. Check mobile crops, text wrapping, long text and focus visibility. Never obscure content or intercept interaction. If a proposal requires moving content, changing structural hierarchy or enlarging a region, offer an in-bounds alternative and request specific authorization for the structural change.

## Map the project by purpose

Identify roles from actual consumers. A single view may contain several. Decide what draws attention, which region stays quiet and what remains unchanged. Do not create missing regions, mascots or routes.

| Existing role | Proportional treatment |
| --- | --- |
| Institutional presentation, homepage or landing | Reserve the richest coherent composition for a focal asset within the available space. Keep the primary action legible. |
| Authentication and onboarding | Use recognizable branding with quiet form surfaces and unambiguous feedback. |
| Work and reading | Protect concentration with stable contrast, restrained texture and no competing peripheral motion. |
| Catalogs and functional categories | Keep scanning predictable. Trace approved category cues across repeated items and sections. |
| Navigation and compact identity | Reuse simplified variants at actual size. Preserve states, geometry and predictable controls. |
| Informational panels | Keep values, charts, legends and semantic cues distinguishable from decoration. |
| Achievements and celebrations | Concentrate expressive detail in the authorized moment and give it a meaningful still. |
| Empty states | Let an existing illustration support the message without overpowering the recovery action. |

Adapt both themes independently to their backgrounds, respecting the selected theme scope. Compare focal hierarchy, material response and [readability](accessibility.md#contrast) in context. A supplied visual reference can guide mood, framing and lighting within usage rights. Preserve the project's own recognizable traits.
