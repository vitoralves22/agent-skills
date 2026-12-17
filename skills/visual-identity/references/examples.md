# Invocation examples

Each block is a complete YAML request. These examples assume no saved profile choices.

## Simple

Omitting `accent-mode` leaves it at `preserve`, which retains existing secondary colors (supplying `accent-palette` alone does not recolor secondary surfaces; set `accent-mode: subtle` or `expressive` to apply complementary accents).

```yaml
palette: petroleum-blue
accent-palette: editorial
accent-mode: preserve
scope: all
mode: preview
```

## Complete profile

```yaml
identity-profile: editorial-elegance
scope: all
mode: preview
```

## Luminous profile

```yaml
identity-profile: transformation-glow
scope: all
mode: preview
```

## Customized profile

```yaml
identity-profile: editorial-elegance
accent-palette: vibrant
motion-intensity: expressive
composition-mode: immersive
scope: all
mode: preview
themes: both
preserve-layout: true
```

## Independent controls

```yaml
art-direction: sculptural
composition-mode: enhanced
surface-treatment: tinted
scope: frontend
mode: preview
```

## Color only

```yaml
palette: petroleum-blue
accent-palette: aurora
accent-mode: expressive
scope: all
mode: preview
themes: both
preserve-layout: true
```

## Realistic artwork with natural motion

```yaml
palette: petroleum-blue
accent-palette: aurora
accent-mode: expressive
asset-style: realistic
asset-color-mode: hybrid
motion-profile: natural
motion-intensity: subtle
scope: all
mode: preview
themes: both
preserve-layout: true
```

## Luminous artwork with cinematic motion

```yaml
palette: petroleum-blue
accent-palette: aurora
accent-mode: expressive
asset-style: luminous
asset-color-mode: adaptive
motion-profile: cinematic
motion-intensity: moderate
scope: all
mode: preview
themes: both
preserve-layout: true
```

## Section accents

```yaml
palette: petroleum-blue
accent-palette: editorial
accent-mode: subtle
accent-distribution: section
scope: frontend
mode: preview
themes: both
preserve-layout: true
```

## Categories with expressive motion

```yaml
palette: petroleum-blue
accent-palette: editorial
accent-mode: expressive
accent-distribution: categorical
asset-style: realistic
asset-color-mode: hybrid
motion-profile: cinematic
motion-intensity: expressive
scope: all
mode: preview
themes: both
preserve-layout: true
```

## Brand only

```yaml
palette: petroleum-blue
scope: all
mode: preview
```

## Subtle accents

```yaml
palette: petroleum-blue
accent-palette: editorial
accent-mode: subtle
scope: all
mode: preview
themes: both
preserve-layout: true
```

## Expressive accents

```yaml
palette: mineral-violet
accent-palette: aurora
accent-mode: expressive
scope: all
mode: preview
themes: both
```

## Fully custom identity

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
