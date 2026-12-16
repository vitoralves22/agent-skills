# Preview and implementation checks

## Optional preview

Use the project's accepted review surface. Where permitted, apply temporary in-memory overrides to the running UI and restore them after capturing the comparison. Keep application files, persisted preferences, credentials, and real user data untouched until the owner requests `mode: apply`. If rendering is unavailable, provide a proposed token map and identify the missing evidence.

Compare the same content, viewport, and state before and after. Show representative screens or brand assets in context for light and dark themes. Include mobile and desktop layouts where applicable. For a theme outside the requested change, show its baseline and check for leaks. Flag absent themes instead of inventing support.

Include a primary action, focus state, and relevant feedback states for interactive surfaces. For standalone assets, compare placement, silhouette, and legibility on intended backgrounds. Inspect the captures for clipping, reflow, new scrollbars, and changes in visual hierarchy.

Present the visual evidence alongside the resolved palette values, role mapping, scope, theme selection, layout constraint, contrast findings, and limitations. For complementary colors, include the chosen subset, target-to-color pairs, derived variants, and any deliberately retained colors. Show categories alongside status indicators and check unaffected siblings for color changes. Stop after presenting the preview so the owner can review or request `mode: apply`.

## After implementation

1. Review the diff against the resolved mapping. Check protected status colors and consumers outside the target scope, including any other theme sharing the same source.
2. Run applicable project checks, targeted tests, and the production build. Exercise affected flows and shared components with keyboard and touch. Recheck loading and failure states.
3. Verify representative views in the running local environment for both themes and viewports against the baseline (and any prior preview, if one was run). For preserved layouts, compare element bounds, wrapping, breakpoints, and navigation. Investigate unexpected differences before declaring success.
4. Report changed files, derived contrast adjustments, evidence per theme, commands and outcomes, and remaining gaps. Distinguish passed, failed, unavailable, and untested checks. Keep local implementation separate from commit, push, or release authorization.
