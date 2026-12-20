# Sequence diagrams

Scope to one operation (HTTP verb/path, CLI command, message handler, use case). Read its entry point, actual invoked methods, relevant contracts, and error/transaction branches. Search for symbols by exact identifier; follow only observed source call sites. Use a small set of participant names with qualified IDs in the evidence table.

- Show callers, entry point, service, persistence or external system only when supported by source.
- Use synchronous or asynchronous messages according to the actual API or observed trace; never infer timing/concurrency merely from a method name.
- Use alt/else, opt, loop and returns only for documented branches. Distinguish explicit transaction boundaries, error handling and external effects.
- A static sequence is a potential execution path, not a runtime trace. Mark interface implementations or dynamic dispatch as unresolved when not established.
- Include source path:line for each message in evidence.md; if runtime traces were explicitly supplied, cite trace IDs separately.
- Deliver Mermaid sequenceDiagram or PlantUML sequence source and validate with the chosen renderer. For SVG/HTML use a locally available compatible renderer; if absent, deliver verified editable source with rendering reported unavailable.
