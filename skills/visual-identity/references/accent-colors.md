# Complementary color systems

Version 0.2.0 adds optional accent modes, theme pairs, target overrides, and reusable project settings. With no new settings, 0.1.0 requests keep the existing secondary colors and workflow. The catalog and project file each have their own schema version.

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

Specific target overrides are deliberate exceptions to the general mode. Disclose them, especially in `preserve` or `monochrome`. No mode or override can bypass scope, protected semantics, or accessibility.

Choose the smallest useful subset. For each proposed assignment, explain its purpose and identify the exact consumer. Keep unmapped roles as they are. Never assign by list position, cycle colors across features, or use the entire palette by default. Compare brand, categories, and statuses together in both themes. Reduce competing emphasis and follow [accessibility checks](accessibility.md) and [validation checks](validation.md).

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

1. Start with the [skill defaults](../SKILL.md#input-contract).
2. Expand each selected preset from its own catalog. Brand and accent names have separate namespaces.
3. Apply project settings and any local slot edits to the selected preset.
4. Apply explicit invocation fields. Each palette input replaces its entire saved selection, including local edits. A new accent selection rebinds retained slot references by ID. Report changes in the preview or implementation summary.
5. Resolve specific overrides against the effective palette. Merge by exact target ID. An explicit entry replaces that target's entire saved entry. Other targets survive. An explicit `color-overrides: {}` clears saved assignments for this run. A literal theme value wins over the referenced slot for that theme only.

Use stable project IDs for roles, categories, components or features. Trace each to its actual scope. If several mappings reach one consumer, prefer the narrowest applicable target. Flag equally specific conflicting mappings. Only change requested themes. Keep the other theme as a control.

Save a versioned project file only when requested as part of `mode: apply` (or when updating an existing project identity file during `apply`). In `audit` or `preview`, propose its contents without writing it. Record the effective choices and applied assignments, including any derived values needed to reproduce the result. Preserve unrelated project decisions and untargeted theme values. Never overwrite a complete pair with a single-theme change. Do not commit the file without explicit permission.

### Example project file

Use integer `schema_version: 1` and the invocation fields relevant to the project, excluding `mode`. This example adjusts one theme of a single slot. The other theme inherits the preset. The target IDs are illustrative.

```yaml
schema_version: 1
palette: petroleum-blue
accent-mode: subtle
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
- When Python 3.9+ and PyYAML are available, optionally run [the read-only resolver](../scripts/resolve.py) from the skill folder with `python3 scripts/resolve.py request.yaml --project path/to/identity.yaml`. Omit `--project` when absent. Omit the request path to read YAML from stdin. The JSON contains candidate colors and only the requested sides of target overrides. Available slots are not assignments. Without the helper, follow these same rules manually. Check target existence, semantic conflicts, and rendered accessibility separately.

## Invocation examples

### Brand only

```yaml
palette: petroleum-blue
mode: preview
```

### Subtle accents

```yaml
palette: petroleum-blue
accent-palette: editorial
accent-mode: subtle
scope: all
mode: preview
themes: both
preserve-layout: true
```

### Expressive accents

```yaml
palette: mineral-violet
accent-palette: aurora
accent-mode: expressive
mode: preview
themes: both
```

### Fully custom identity

```yaml
palette:
  primary: "#314E82"
  primary_dark: "#A5C4FF"
  primary_soft: "#E8EFFF"
  primary_deep: "#192B49"
scope: frontend
mode: preview
themes: both
preserve-layout: true
accent-mode: subtle
accent-palette:
  colors:
    accent-1: {light: "#435F51", dark: "#9BCEB2"}
    accent-2: {light: "#725182", dark: "#CEB8E4"}
color-overrides:
  research-icon: {accent: accent-1}
  collection-marker: {accent: accent-2, dark: "#D2BDEA"}
  milestone: {light: "#806526", dark: "#D4B86F"}
```
