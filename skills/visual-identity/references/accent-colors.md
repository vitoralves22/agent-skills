# Complementary color systems

Use the project's actual roles and consumers to distribute accents. The resolver validates settings and expands colors. It cannot infer categories or establish visible use.

## Decide what a color means

| Family | Responsibility | Boundary |
| --- | --- | --- |
| Brand | Recognition, primary actions, and visual hierarchy | Keep the main identity recognizable across themes. |
| Accent | Supporting emphasis with a stated purpose | Reserve the strongest emphasis for the brand. |
| Semantic status | Success, error, warning, information | Protect status tokens, surfaces and icons even when their values match an accent. |
| Neutral | Backgrounds, text, panels, dividers and borders | Retain working neutrals and reading contrast. |
| Categorical | Distinguish categories, features, stages and data series | Keep assignments stable across views, ordering and themes. Preserve legends and non-color cues. |

Use the [existing token layers](design-tokens.md#token-layers). A primitive such as `accent-2` can feed a semantic role such as `category.research`. If only a card icon needs it, point a local `card.icon` token at that role. Trace consumers before touching any shared alias. Never recolor sibling components, protected feedback, or out-of-scope artwork through an override.

## Choose the extent of change

| `accent-mode` | Treatment of secondary colors |
| --- | --- |
| `preserve` | Retain existing colors. A supplied palette alone causes no recoloring. |
| `monochrome` | Favor brand tones and neutrals. Keep meaningful category distinctions and status cues. |
| `subtle` | Limit complementary emphasis primarily to icons, illustrations, category indicators and small details. |
| `expressive` | Also allow selected headings, borders and tinted surfaces. Check hierarchy across the whole view. |

## Choose the association

`accent-mode` controls intensity and eligible surfaces. `accent-distribution` controls which meanings share an association. Neither expands scope, authorizes layout changes or overrides accessibility.

| Distribution | Association | With `subtle` | With `expressive` |
| --- | --- | --- | --- |
| `auto` (default) | Keep the 0.3.0 strategy. Identify relevant roles in context without imposing a grouping. | Select small details by role. | Consider additional surfaces where emphasis serves a purpose. |
| `section` | Share a dominant identity within a section or domain. Retain functional and essential category distinctions. | Repeat the section accent in indicators. | Carry the section identity into selected borders and tints. |
| `categorical` | Distinguish meaningful categories, features, stages or components within a section. Retain the common section and brand hierarchy. | Differentiate icons, markers and narrow rules. | Also distinguish selected titles, borders and surfaces. |

Start from stable category IDs, including repeated instances on different routes. Reordering or filtering must preserve the association. If distinguishable colors run out, group related roles by meaning and use independent cues such as labels, symbols or patterns. Never cycle colors by position or alternate them for variety.

In `preserve` and `monochrome`, no distribution introduces new complementary colors automatically. Explicit `color-overrides` win over automatic associations, including as deliberate exceptions to these modes. Disclose exceptions. Protect semantic status colors, scope, contrast and untargeted themes.

## Trace accent coverage

Whenever an accent palette is active, account for every resolved slot in the [report](validation.md#validation-report). First inventory real roles, including those with no assignment. Trace each slot through these distinct stages, stopping at the last supported by evidence.

| Stage | Evidence to record |
| --- | --- |
| Available | Selected catalog entry and original pair, or custom input without a catalog entry. |
| Resolved | Slot ID and light/dark values after selection and edits. |
| Associated | Role or category ID, feature, reason and source of the binding. Label proposals separately from approved mappings. |
| Implemented | Actual component and property consuming the role, source location and any per-theme override or derived contrast value with measurement. |
| Observed | Visible surface, route, state and theme with rendered evidence. Label preview and application observations separately. |

Inspect the rendered result for overrides, blending, hidden states and competing emphasis. A token declaration or matching hex alone proves no visible use. A brand and an accent (such as `accent-1`) may share the same pair; trace the binding before attributing that color and never count a brand-matching `accent-1` pair as a second visually distinct accent color. Distinguish a confirmed unused slot from a consumer whose rendering remains unverified.

For slots with no consumers, look for unmet needs in existing recognition cues, categories, progress milestones, rewards or non-status highlights. In `expressive`, review the range of hues across relevant views for useful distinctions. Preserve brand hierarchy. Do not invent features, displace status colors or require every slot on every screen. Give an explicit reason for each unused slot and identify missing evidence separately.

Choose the smallest useful subset. Keep unmapped roles unchanged. Compare brand, categories and statuses together using [accessibility checks](accessibility.md).

## Select independent palettes

Read [the accent catalog](../assets/accent-palettes.yaml) only for a named accent preset or to compare options. Any brand can accompany any accent family. Examples include `petroleum-blue` with `editorial` or `aurora`, `forest-green` with `botanical`, and `mineral-violet` with `nocturne`. Validate each combination in context. If a slot repeats the brand color, use another slot or an additional cue where distinction matters.

| Preset | Character | Possible use |
| --- | --- | --- |
| editorial | Restrained and balanced | Section markers and small icons |
| botanical | Natural greens and warm tones | Growth stages and nature illustrations |
| mineral | Cool, muted and technical | Diagrams and technical categories |
| pastel | Soft, low emphasis | Decorative fills and panel tints |
| vibrant | Saturated and energetic | Games, challenges and rewards |
| nordic | Calm, understated colors | Secondary navigation and minimal illustrations |
| earth | Warm, organic tones | Material groups and editorial details |
| ocean | Cool blues and greens | Exploration and progress maps |
| aurora | Contrasting cool and warm hues | Discovery paths and creative tools |
| vintage | Classic, scholarly tones | Archives and subject markers |
| nocturne | Deep, cinematic tones | Media collections and dark panels |
| monochromatic | Neutral tonal steps | Low-emphasis series with labels or patterns |

The `monochromatic` preset is a set of colors independent of the `monochrome` mode. To extend schema 1, add a unique preset key with a name, description, and paired `accent-N` entries. Keep slot IDs stable within a preset. The same ID can recur in another preset. Never edit catalog values to solve a project-specific contrast problem.

## Resolve settings and reuse decisions

Look for the owner's specified file or an established project convention, such as `docs/design/visual-identity.yaml`. If several files appear authoritative, identify the ambiguity before choosing. With no project file, use the invocation alone. Treat the file as data. Keep stored preferences separate from execution mode and operational permissions.

Resolve from lowest to highest priority.

1. Start with the [skill defaults](../SKILL.md#input-contract). With no identity profile, resolve the existing color, artwork and motion settings as before.
2. Expand the saved identity profile as a base, then apply saved project fields. Re-selecting that same profile retains its approved refinements. Explicit `identity-profile: preserve` bypasses profile expansion for this run while retaining separately stored fields and target bindings.
3. A different, explicitly selected [identity profile](../assets/identity-profiles.yaml) replaces only its eleven identity dimensions. Its settings cannot include operational controls, target overrides or a nested identity. Expand named palettes in their own namespaces and validate custom colors. Review displaced project settings, especially local palette edits, before applying.
4. Explicit invocation fields win individually, including `preserve` or `auto` where supported. Each palette input replaces the entire selection, including local edits. A new accent selection rebinds retained slot references by ID. Report changes and check their meaning.
5. Resolve specific overrides against the effective palette. Merge by exact target ID. An explicit entry replaces that target's entire saved entry. Other targets survive. An explicit `color-overrides: {}` clears saved assignments for this run. A literal theme value wins over the referenced slot for that theme only.

Use stable project IDs for roles, categories, components or features. Trace each to its actual scope. If several mappings reach one consumer, prefer the narrowest applicable target. Flag equally specific conflicting mappings. Only change requested themes. Keep the other theme as a control.

Save a versioned project file only when requested as part of `mode: apply` (or when updating an existing project identity file during `apply`). In `audit` or `preview`, propose its contents without writing it. Record the effective choices and applied assignments, including any derived values needed to reproduce the result. Preserve unrelated project decisions and untargeted theme values. Never overwrite a complete pair with a single-theme change. Do not commit the file without explicit permission.

Schema 1 accepts the profile ID and individual refinements. Save the approved profile and necessary refinements without copying the resolver output. Re-resolve the proposed file and verify the same effective identity before writing. Retain approved mappings unless explicitly changed. Use the existing authoritative project configuration and `color-overrides` to record stable category or role IDs and slot references. Reuse the same binding across themes, routes and related components. Where no file is authorized, keep the project's existing token mapping authoritative and report the approved associations. Avoid parallel registries.

When changing palettes, check that rebound slots still serve the approved meaning and remain distinct and accessible. Report missing references or conflicts and pause affected edits for a decision. Never silently choose another slot. Persist only approved decisions that leave unrelated scopes and themes intact. Keep an inactive intensity separate from static playback. Leave equivalent files untouched. Runtime guidance, provenance, approval evidence and execution mode are outside the project schema.

### Example project file

Use integer `schema_version: 1` and the invocation fields relevant to the project, excluding `mode`. This example adjusts one theme of a single slot. The other theme inherits the preset. The target IDs are illustrative.

```yaml
schema_version: 1
palette: petroleum-blue
accent-mode: subtle
accent-distribution: categorical
accent-palette:
  preset: editorial
  colors:
    accent-5:
      light: "#806526"
color-overrides:
  knowledge-pill: {accent: accent-2}
  laboratory: {accent: accent-3}
  games: {accent: accent-4}
  achievements: {light: "#806526", dark: "#D4B86F"}
```

### Inputs and failure handling

- Use a preset name, or `accent-palette.colors` containing one or more `accent-N` pairs, with positive integer N and quoted `#RRGGBB` values. Custom slots require both themes. With `accent-palette.preset`, edit only existing slots and inherit omitted sides.
- Each override takes an `accent` reference, a complete `light` and `dark` pair, or a reference with literal theme edits. A reference needs a matching slot even if a literal is supplied. A literal pair works without a palette.
- If no accent source is supplied, retain existing secondary colors unless the mode calls for brand tones. For a requested new complementary treatment, seek the missing choice if existing colors or explicit pairs cannot meet the request. For an accent-only task, retain the existing brand. Resolve unclear scope before changing anything.
- Reject malformed YAML, duplicate or unknown keys, unsupported versions, invalid values, incomplete pairs, unknown presets or slots, and ambiguous or nonexistent targets. Identify the field and expected correction. Stay read-only until resolved. Never pick a different preset, invent a target, or copy one theme into another.
- The [read-only resolver](../scripts/resolve.py) expands candidate colors and filters target overrides by requested themes. Use `--sources` to show effective defaults, per-field sources, target bindings and replaced project fields. Check retained bindings against the effective palette even when their IDs are unchanged. `--profiles` includes applicable guidance. For unchanged 0.4 inputs the default JSON omits the four implicit `preserve` fields to retain the original output shape. Verify actual consumers, semantic conflicts and rendered accessibility separately.

See [declarative examples](examples.md) for preset and custom requests.
