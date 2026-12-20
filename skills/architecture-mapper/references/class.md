# Class diagrams

Use the AST-backed extractor for Java (JDK source launcher and compiler API, no Maven/Gradle build) and TypeScript (Node.js plus the project's installed TypeScript compiler). This supports Java classes, interfaces, records, enums, annotations and named nested member types; TypeScript named top-level and namespace member class, interface and enum declarations, including explicit constructor parameter properties.

```bash
python3 "$SKILL_DIR/scripts/map_architecture.py" class \
  --root "$PROJECT" --module catalog --scope backend \
  --detail-level standard --format html --mode preview --out "$PREVIEW_DIR/classes"
```

For frontend choose `--scope frontend`; `all` selects Java and TS. `--include-tests` opts into tests. `--out` must be empty/new; preview outside the project, apply within it. Use `--reuse-model` for a previously generated model. If more than 1000 source files match, narrow scope or raise `--max-files` deliberately. For multiple modules use --group-by module. See [comparison](comparison.md). No dependency is auto-installed. Check the command summary and warnings, then inspect only relevant nodes/edges in model.json.

## Semantics and detail

- overview: names and kinds plus resolvable heritage and typed-field edges.
- standard: attributes and non-private method signatures plus signature dependencies.
- complete: include private methods; still no method bodies.
- Heritage arrows represent explicit extends/implements. Fields are typed references, not automatic aggregation/composition. Signature dependencies are references in declared types, not runtime calls or dependency-injection proof.
- Model holds stable qualified IDs, member declarations, source-relative paths, lines and edge evidence. Simple display names are disambiguated if duplicated. Preserve generic structure in model; visual labels may be simplified for renderer compatibility.
- Resolution is syntactic and deliberately conservative: Java explicit imports, same-package and nested names, and unique indexed wildcard candidates. Ambiguous wildcard matches are skipped. TS supports same-file, named, default and namespace relative imports. Explicit external heritage is shown as a boundary node. Generic heritage arguments are separate type dependencies. No external classpath analysis, TypeScript path aliases/barrels/re-exports, inferred types, dynamic dispatch, local/anonymous declarations or reflection. Generic type shadowing and duplicate classpaths need review; it is not a semantic compiler model. Missing edges are not proof of independence.
- Check a sample of edge evidence against actual declarations; review imports and any shadowed symbols. Avoid inferring cardinalities from a collection or DI from an annotation alone. Do not add manually inferred edges without source evidence.
- For other languages or unavailable AST tooling, inspect targeted declarations and use the language's already-installed parser if available. Otherwise label output as a manual static estimate; never fake extracted coverage. Never download parsers without user permission.

For Quarkus/Spring, a class annotation can identify REST resource, service, bean or repository when actually present. Angular decorators can identify components, services and directives; do not infer stereotypes only by filenames. Preserve base UML kinds even when adding a role stereotype. If a large graph exceeds readability, use an overview and separate module diagrams.
