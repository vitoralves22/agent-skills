// Parse source only. Do not load project configuration or run builds.
const fs = require("node:fs"),
  path = require("node:path");
const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const root = input.root;
let ts;
try {
  ts = require(
    input.compiler ||
      require.resolve("typescript", {
        paths: [root, ...input.files.map((f) => path.dirname(f))],
      }),
  );
} catch (_) {
  console.error(
    "TypeScript compiler not found in project dependencies; no TypeScript classes extracted.",
  );
  process.exit(2);
}
for (const file of input.files) {
  const sf = ts.createSourceFile(
    file,
    fs.readFileSync(file, "utf8"),
    ts.ScriptTarget.Latest,
    true,
  );
  if (sf.parseDiagnostics?.length) {
    for (const d of sf.parseDiagnostics)
      console.error(
        `Parse error: ${file}: ${ts.flattenDiagnosticMessageText(d.messageText, " ")}`,
      );
    continue;
  }
  const imports = [];
  const text = (x) => x?.getText(sf) ?? "";
  const line = (x) => sf.getLineAndCharacterOfPosition(x.getStart(sf)).line + 1;
  const mods = (x) => (ts.canHaveModifiers(x) ? ts.getModifiers(x) || [] : []);
  const vis = (x) =>
    mods(x).some((m) => m.kind === ts.SyntaxKind.PrivateKeyword) ||
    ts.isPrivateIdentifier(x.name || {})
      ? "private"
      : mods(x).some((m) => m.kind === ts.SyntaxKind.ProtectedKeyword)
        ? "protected"
        : "public";
  const annotations = (x) =>
    (ts.canHaveDecorators(x) ? ts.getDecorators(x) || [] : []).map(text);
  for (const s of sf.statements)
    if (ts.isImportDeclaration(s) && ts.isStringLiteral(s.moduleSpecifier)) {
      const from = s.moduleSpecifier.text,
        clause = s.importClause;
      if (!clause) continue;
      if (clause.name)
        imports.push({ local: clause.name.text, imported: "default", from });
      if (clause.namedBindings && ts.isNamespaceImport(clause.namedBindings))
        imports.push({
          local: clause.namedBindings.name.text,
          imported: "*",
          from,
        });
      if (clause.namedBindings && ts.isNamedImports(clause.namedBindings))
        for (const e of clause.namedBindings.elements)
          imports.push({
            local: e.name.text,
            imported: e.propertyName?.text || e.name.text,
            from,
          });
    }
  function* declarations(statements, prefix = "") {
    for (const statement of statements) {
      if (
        ts.isModuleDeclaration(statement) &&
        ts.isIdentifier(statement.name) &&
        statement.body &&
        ts.isModuleBlock(statement.body)
      ) {
        yield* declarations(
          statement.body.statements,
          prefix + statement.name.text + ".",
        );
      } else yield [statement, prefix];
    }
  }
  for (const [s, prefix] of declarations(sf.statements)) {
    const kind = ts.isClassDeclaration(s)
      ? "class"
      : ts.isInterfaceDeclaration(s)
        ? "interface"
        : ts.isEnumDeclaration(s)
          ? "enum"
          : null;
    if (!kind || !s.name) continue;
    const name = prefix + s.name.text,
      qualified =
        path.relative(root, file).split(path.sep).join("/") + "#" + name;
    const fields = [],
      methods = [],
      ext = [],
      impl = [];
    for (const h of s.heritageClauses || [])
      for (const t of h.types)
        (h.token === ts.SyntaxKind.ExtendsKeyword ? ext : impl).push(text(t));
    for (const m of s.members) {
      if (
        ts.isPropertyDeclaration(m) ||
        ts.isPropertySignature(m) ||
        ts.isEnumMember(m)
      ) {
        fields.push({
          name: text(m.name),
          type: text(m.type),
          visibility: vis(m),
          line: line(m),
          annotations: annotations(m),
        });
      } else if (
        ts.isMethodDeclaration(m) ||
        ts.isMethodSignature(m) ||
        ts.isConstructorDeclaration(m) ||
        ts.isGetAccessorDeclaration(m) ||
        ts.isSetAccessorDeclaration(m)
      ) {
        const ctor = ts.isConstructorDeclaration(m);
        const params = m.parameters.map((p) => ({
          name: text(p.name),
          type: text(p.type),
        }));
        methods.push({
          name: ctor ? name : text(m.name),
          return: text(m.type),
          params,
          visibility: vis(m),
          line: line(m),
          typeParameters: (m.typeParameters || []).map((t) => t.name.text),
        });
        if (ctor)
          for (const p of m.parameters)
            if (
              mods(p).some((a) =>
                [
                  ts.SyntaxKind.PublicKeyword,
                  ts.SyntaxKind.PrivateKeyword,
                  ts.SyntaxKind.ProtectedKeyword,
                  ts.SyntaxKind.ReadonlyKeyword,
                ].includes(a.kind),
              )
            )
              fields.push({
                name: text(p.name),
                type: text(p.type),
                visibility: vis(p),
                line: line(p),
                annotations: annotations(p),
              });
      }
    }
    console.log(
      JSON.stringify({
        id: "ts:" + qualified,
        name,
        qualified,
        package: path.dirname(path.relative(root, file)),
        declarationHash: require("node:crypto")
          .createHash("sha256")
          .update(text(s))
          .digest("hex"),
        language: "typescript",
        path: file,
        line: line(s),
        kind,
        annotations: annotations(s),
        imports,
        fields,
        methods,
        extends: ext,
        implements: impl,
        typeParameters: (s.typeParameters || []).map((t) => t.name.text),
        default: mods(s).some((m) => m.kind === ts.SyntaxKind.DefaultKeyword),
      }),
    );
  }
}
