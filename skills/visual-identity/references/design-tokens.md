# Mapping brand colors

Find the editable source of truth and trace its aliases through theme overrides to rendered consumers. Include hard-coded values, asset fills, and generated outputs in the inventory. Edit source definitions through the project's normal workflow.

## Palette input

A preset name selects one top-level catalog entry. A custom palette supplies the same four keys directly. For example, a scoped preview can use this input.

```yaml
mode: preview
scope: auth
themes: both
preserve-layout: true
palette:
  primary: "#314E82"
  primary_dark: "#A5C4FF"
  primary_soft: "#E8EFFF"
  primary_deep: "#192B49"
```

Validate all four values before mapping. Keep custom inputs local to the request unless the owner asks to save the project identity configuration. Do not modify the preset catalog as part of applying a palette.

## Token layers

| Layer | Purpose | Example |
| --- | --- | --- |
| Primitive | Store a raw color once in the project's naming scheme | `brand.primary` |
| Semantic | Assign a role per theme and pair it with its foreground or surface | `action.fill`, `action.label` |
| Component | Isolate a component-specific need when a shared role cannot express it safely | `signInButton.fill` referencing `action.fill` |

Try `primary` for light-theme brand roles and `primary_dark` for dark-theme brand roles. The latter names its intended theme and may be the lighter color. Try `primary_soft` and `primary_deep` for tinted surfaces. Check actual contrast before selecting foregrounds, links, focus indicators, or interactive states. Retain existing neutrals where they work.

For each proposed edit, trace the primitive, semantic role, optional component override, theme, and consumers. If a shared primitive also feeds an error message, keep the original value for that message and redirect only the brand role. Apply the same isolation to other scopes and untargeted themes. If isolation is impossible within scope, report the dependency and stop that edit.

Identical hex values can represent different roles. Classify each use before changing it. Keep the geometry and proportions of approved marks and use authorized variants on suitable backgrounds.
