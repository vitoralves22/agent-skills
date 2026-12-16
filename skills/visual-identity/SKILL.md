---
name: visual-identity
description: Audit, prototype, or implement a product's visual identity through brand palettes, complementary colors, and design tokens across UI, authentication, and brand assets. Use for palette changes, theme consistency reviews, and visual rebranding.
metadata:
  version: "0.3.0"
---

# Visual identity

Read applicable project instructions and inspect the current worktree. Use the project's design system, approved assets, and review environment. Keep unrelated work intact.

## Input contract

Accept these fields in YAML or infer explicit choices from the request. Check for an existing project identity configuration in the project's documented design location or at `docs/design/visual-identity.yaml` when applicable. State the resolved settings and their sources before acting.

| Field | Accepted values | If omitted |
| --- | --- | --- |
| `palette` | A key in [the preset catalog](assets/palettes.yaml) or a mapping of `primary`, `primary_dark`, `primary_soft`, `primary_deep` to quoted `#RRGGBB` values | Keep the current brand unless changing it. Obtain the intended palette for a brand change. |
| `scope` | `frontend` (product UI), `auth` (authentication screens), `branding` (brand assets), `all` (their union) | Audit all. For preview or apply, confirm scope if unclear. |
| `mode` | `audit`, `preview`, `apply` | `audit` |
| `preserve-layout` | Boolean `true` or `false` | `true` |
| `themes` | `light`, `dark`, `both` | `both` |
| `accent-mode` | `preserve`, `monochrome`, `subtle`, `expressive` | `preserve` existing secondary colors |
| `accent-palette` | Independent preset or custom theme pairs | No added palette |
| `color-overrides` | Project targets mapped to accent references or theme colors | No overrides |

Read [accent colors](references/accent-colors.md) only for complementary colors, overrides, or project configuration. Resolve defaults → selected presets → project settings → explicit inputs → target overrides. Keep unassigned roles unchanged. A stored configuration supplies defaults only and never triggers `apply` mode on its own.

Load catalogs only for preset selection or lookup. For a custom brand palette, see [the input example](references/design-tokens.md#palette-input). For invalid or conflicting inputs, identify the issue and keep work read-only until resolved. Never silently substitute a preset or broaden scope.

## Workflow

Trace affected colors and consumers with [design tokens](references/design-tokens.md) when mapping roles. Keep the brand dominant. Protect success, error, warning, and information colors, including shared aliases. Preserve business rules, functionality, accessibility, and out-of-scope assets (including logos, icons, and illustrations). Avoid global color replacement. Preserve geometry, type metrics, spacing, and navigation when `preserve-layout` is true. When false, limit layout edits to those explicitly requested and approved.

1. **Audit** — Inspect without writing files or changing application state. Report current tokens, affected surfaces, accessibility findings, and prioritized recommendations with source locations. Treat any supplied palette as a candidate only. Stop here in audit mode.
2. **Preview** — Optional stage when the owner wants to inspect changes before editing project files. Use a reversible, non-persistent prototype without editing application files. Present the current and proposed appearance using [visual validation](references/validation.md) and wait for the owner to request `apply`.
3. **Apply** — Implement directly in the local working tree when the owner requests `mode: apply`; a prior `preview` is optional and never required. Never silently downgrade `mode: apply` to `preview`. Stop before editing only when inputs are invalid, conflicting, or missing required scope/palette decisions. If a supplied color fails contrast in a specific role, derive the closest accessible token for that role, keep the supplied values where they pass, and disclose every adjustment in the report. Make the smallest scoped changes, inspect the diff, and verify the live application using [implementation checks](references/validation.md) so the owner can test directly in the local environment and adjust or revert via version control.

For every mode, evaluate relevant pairs and states with [accessibility checks](references/accessibility.md). Present light and dark results separately. For a single target theme, show the other as an unchanged control. Label unsupported or unverified views. Report evidence, limitations, and any pending decision.

## Operational restrictions

- Local implementation (`mode: apply`) does not authorize committing, pushing, deploying, or publishing.
- Obtain explicit authorization before committing, pushing, deploying, or modifying any remote environment.
- Preserve all pre-existing changes in the worktree.
