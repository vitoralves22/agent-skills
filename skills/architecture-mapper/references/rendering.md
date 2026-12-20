# Output, validation and presentation

Keep editable Mermaid (.mmd), PlantUML (.puml) or Graphviz (.dot) sources plus model.json or evidence.md. When SVG or HTML is requested, prefer an installed local renderer. The class script writes DOT alongside SVG. Offline HTML renders local SVG from an embedded model with JavaScript. Direct SVG output requires Graphviz. For other diagram types use appropriate local tooling; preserve editable source and report missing rendering dependencies rather than silently changing the requested diagram notation. Never send source or diagrams to remote renderers.

Use meaningful titles, legend for the relationship semantics, consistent directions and readable labels. Separate large diagrams into scope-level overviews and modules; avoid arbitrary truncation. Prefer stable names, order, IDs and deterministic layout. Do not use color alone for meaning.

Validate:
1. Check node IDs, edge endpoints and evidence; verify sample source declarations. Check scope, test exclusion, duplicate names and unresolved relations.
2. Run the relevant installed renderer when feasible (e.g. `dot -Tsvg classes.dot -o classes.svg`); never report a syntax/render test that was not run. Open the output locally where supported and inspect labels, arrows, legibility and clipping. If Mermaid/PlantUML renderers are missing, identify that limit and supply source.
3. On previews, verify the project is unchanged (compare Git status before/after when available). On apply, verify diff is documentation only. Keep generated files out of application source.
4. Provide output paths and a short coverage report: diagram kind, modules included, source revision, parser/renderer, declaration and edge counts where available, unresolved references/parse warnings and validation status.

For HTML containing data, escape source-derived text and do not inject arbitrary JavaScript. For any browser preview, serve only the explicit output directory, not the user's project.
