---
name: visual-identity
description: Audit, preview, or implement a product's visual identity across UI, authentication, and brand assets. Use for palettes, accents, design tokens, theme consistency, identity profiles, contextual art direction, institutional artwork, mascots and decorative motion.
metadata:
  version: "0.7.0"
---

# Visual identity

Read applicable project instructions and inspect the worktree. Use the project's design system, approved assets, and review environment. Preserve pre-existing changes, business rules, functionality and accessibility.

## Input contract

Accept YAML or explicit choices in the request. Look for project defaults in the documented design location or `docs/design/visual-identity.yaml`. Report effective settings and sources before acting.

| Field | Accepted values | Default |
| --- | --- | --- |
| `identity-profile` | `preserve`, `editorial-elegance`, `transformation-glow`, `botanical-realism`, `minimal-realism` | `preserve` |
| `art-direction` | `preserve`, `editorial`, `botanical`, `luminous`, `minimal`, `digital`, `sculptural` | `preserve` |
| `composition-mode` | `preserve`, `enhanced`, `immersive` | `preserve` |
| `surface-treatment` | `preserve`, `neutral`, `tinted`, `atmospheric` | `preserve` |
| `palette` | [Preset](assets/palettes.yaml) or [custom mapping](references/design-tokens.md#palette-input) of `primary`, `primary_dark`, `primary_soft`, `primary_deep` to quoted `#RRGGBB` | Keep current brand. Obtain the palette for a brand color change. |
| `scope` | `frontend` (product UI), `auth` (authentication screens), `branding` (brand assets), `all` (union) | Audit all. For preview or apply, confirm if unclear. |
| `mode` | `audit`, `preview`, `apply` | `audit` |
| `preserve-layout` | Boolean | `true` |
| `themes` | `light`, `dark`, `both` | `both` |
| `accent-mode` | `preserve`, `monochrome`, `subtle`, `expressive` | `preserve` |
| `accent-distribution` | `auto` (contextual), `section`, `categorical` | `auto` |
| `accent-palette` | Independent preset or custom theme pairs | No added palette |
| `color-overrides` | Project targets mapped to accent references or theme colors | No overrides |
| `asset-style` | `preserve`, `minimalist`, `illustrative`, `realistic`, `luminous`, `sculptural`, `digital` | `preserve` |
| `asset-color-mode` | `preserve`, `natural`, `adaptive`, `hybrid` | `preserve` |
| `motion-profile` | `preserve`, `static`, `natural`, `cinematic`, `luminous` | `preserve` |
| `motion-intensity` | `preserve`, `subtle`, `moderate`, `expressive` | `preserve` |

Use [simple fields, a complete profile or a profile with overrides](references/examples.md). Resolve defaults → saved profile and project refinements → newly selected profile → explicit fields → target overrides. Profiles never set scope, mode, themes or layout. Project schema 1 excludes mode. Profiles and stored settings grant no approval. Keep invalid or conflicting work read-only. Never substitute silently or expand scope.

Optionally run [the resolver](scripts/resolve.py) with Python 3.9+ and PyYAML, e.g. `python3 scripts/resolve.py request.yaml --project path/to/identity.yaml --sources --profiles`. Omit missing project files and use stdin for an omitted request. Without the helper, follow the same [precedence rules](references/accent-colors.md#resolve-settings-and-reuse-decisions).

## Select relevant guidance

- **Direction** — For active art, composition, surface or identity choices, use [art direction](references/art-direction.md). Look up [identity profiles](assets/identity-profiles.yaml) only for the selected profile, including its `ui` guidance and any theme-scoped `action_colors` (separate from `art_colors`). Explicit fields govern conflicting guidance.
- **Color** — Trace [tokens and consumers](references/design-tokens.md). For accents, overrides or project settings, use [accent colors](references/accent-colors.md). Keep unassigned roles unchanged. Trace every active slot to rendered evidence or explain the gap; when `accent-1` repeats the brand primary, do not count that pair as a second visually distinct color. Protect brand hierarchy and status aliases. Avoid global replacement.
- **Graphics** — For artwork changes or detailed asset review, read [brand assets](references/brand-assets.md) and only the selected [asset profile](assets/asset-profiles.yaml) if needed. Style `preserve` locks brand geometry. Color `preserve` retains prior token and override behavior.
- **Motion** — For motion or animated asset changes and reviews, use [motion design](references/motion-design.md) and the selected [motion profile](assets/motion-profiles.yaml) if needed. `static` overrides intensity. Protect essential loading, feedback and comprehension transitions. Changed animated or articulated assets require [integrity checks](scripts/validate_asset.py) (where a compatible raster rig exists; for SVG, CSS or Canvas without one, use real renderer evidence and disclose limitations without fabricating a rig) and [temporal validation](references/validation.md#temporal-validation).

Load catalogs only for lookup. Reuse resolved guidance. Skip art, graphics and motion references for color-only work and retain geometry, typography, surfaces and playback. Isolate shared consumers by scope and theme or report the dependency and stop that edit. With a complete identity profile and `preserve-layout: true`, compatible surface finishes, typographic variations and internal visual refinements may be applied inside approved bounds while preserving outer structure, dimensions, navigation, order, touch targets, content and flows; simple palette-only calls remain color-only. Even with `preserve-layout: false`, only explicitly approved structural layout edits are allowed.

## Workflow

Keep execution idempotent. Compare the observed state with the resolved target per consumer and theme. Retain matching work and approved files. If already satisfied, report the evidence without edits, regeneration or configuration rewrites. Avoid unrelated refactors.

1. **Audit** — Inspect relevant tokens, composition, surfaces, assets, motion, dependencies and accessibility in scope. Treat inputs as candidates. Report findings, source locations and prioritized opportunities. Stop without writing files or changing application state.
2. **Preview** — Provide a reversible [comparison](references/validation.md#preview), navigable where feasible, with evaluable playback for motion changes. When an explicit request asks for multiple previews, treat all variants as one single comparison isolated from the same baseline state and ask for evaluation only once at the end. Leave application files and preferences untouched. Request approval of the specific proposal and stop.
3. **Apply** — Require an explicit apply request. Honor direct, fully specified color changes without a prior preview. Reuse approved artwork and motion. Obtain approval before implementing new representations, changed behavior or material deviations. Never silently switch modes. Apply the smallest local diff, [persist when appropriate](references/accent-colors.md#resolve-settings-and-reuse-decisions) and [verify the running application](references/validation.md#after-implementation).

Use [accessibility checks](references/accessibility.md) and the [validation report](references/validation.md#validation-report) in every mode. For failing colors derive the closest accessible role token, retain passing uses and disclose adjustments. Keep implementation open for critical defects, introduced regressions or pending required checks.

Run [browser automation](references/validation.md#browser-automation) headless unless explicitly authorized otherwise. Never interrupt existing services. Commit, push, deployment, publication and remote changes each require separate explicit authorization.
