# Component, package and dependency diagrams

Choose the abstraction deliberately:
- Package: group declarations by actual package/module/path; edges summarize confirmed cross-package references. Use AST model edges for Java/TS where useful. Label the number or representative references; avoid inventing a layer hierarchy.
- Component: show separately identifiable components and interfaces, their responsibilities and actual dependencies. Use manifests, DI wiring, API definitions and source references.
- Dependency: distinguish source/type dependencies, declared build dependencies, and runtime/service dependencies. Read actual pom/Gradle/package manifests and lockfiles if relevant; never execute build scripts merely to discover dependencies. Mark transitive dependencies only if evidenced by lockfiles or existing dependency reports.

Keep internal/external and module boundaries explicit. Arrow direction is dependent -> dependency; document the convention. Avoid mixing a static import with a runtime HTTP request under the same edge label. Surface cycles only after identifying actual directed edges and list supporting evidence. Create separate diagrams per concern as needed.

Use Mermaid flowchart, PlantUML component/package, or Graphviz DOT. Keep evidence.md with source path and line for each node/edge (or representative evidence for an explicitly aggregated edge).
