# Accessibility checks

Use the project's accessibility requirements. For web interfaces, check the relevant [WCAG 2.2](https://www.w3.org/TR/WCAG22/) A and AA criteria below. Record any stricter local targets.

## Contrast

Measure the foreground against its actual adjacent background after resolving aliases, opacity, overlays, and state styles. Check the least favorable area behind content on gradients or images. For each pair, record the theme, component, state, resolved colors, ratio, threshold, and result. Compare before rounding.

| Use | Minimum contrast |
| --- | --- |
| Ordinary text, including placeholder and error text | 4.5:1 |
| Large text (at least 18 pt regular or 14 pt bold) | 3:1 |
| Visual information needed to identify controls, states, or meaningful graphics against adjacent colors | 3:1 |

Apply the exceptions in [1.4.3](https://www.w3.org/TR/WCAG22/#contrast-minimum) and [1.4.11](https://www.w3.org/TR/WCAG22/#non-text-contrast) where relevant. Distinguish logotypes and inactive controls from ordinary labels and actionable controls.

For example, white text on `#80BCCB` measures about 2.11:1. Using `#20363D` text on that same fill gives about 6.02:1. A preset alone cannot guarantee readable text.

## Interaction and meaning

- Inspect default, hover, keyboard focus, active or pressed, selected, disabled, loading, success, warning, information, and error states where present. Check that states remain distinct, including during theme transitions. Check that keyboard focus remains visible and is never fully hidden by author-created content.
- Verify keyboard and touch operation. Make information available without hover. Check that selection, links, validation, and status remain identifiable without color alone, especially when the brand resembles a status color.
- Compare category and status cues side by side in both themes. Test charts, legends, and icons without hue differences. Add labels, shapes, patterns, or another independent cue where meaning would be lost.
- If a pairing fails, try another foreground, surface, or scoped alias while keeping status colors intact. Use a separate derived token with its measured contrast, or restrict the original to suitable passing uses (such as graphical marks or fills). Never edit the preset catalog. In `preview`, propose the derived values; in `apply`, apply the accessible derived tokens directly and disclose every adjustment with its measured contrast in the report. Separate existing defects from introduced regressions and mark unresolved measurements as unverified.

Report coverage of these checks only. A color review cannot establish full accessibility conformance.
