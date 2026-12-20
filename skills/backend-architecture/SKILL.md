---
name: backend-architecture
description: Audit, design, structurally refactor and verify modular Java/Quarkus REST backends. Use for JDBC-to-Panache migrations, shared CRUD and typed queries, service-owned business rules, safe API and data evolution, and Morfiva's catalog, assessments, labs, play, progress and offline sync.
metadata:
  version: "0.2.0"
---

# Backend Architecture

Use a modular monolith with physical packages by business feature and layer. Require structural improvement in the authorized scope and verify it against repository and runtime evidence.

## Invocation

Accept optional YAML after `$backend-architecture` or equivalent natural language. Default to `mode: audit` unless the user clearly requests implementation. Resolve and report effective options using the [parameter contract](references/parameters.md), which defines defaults and accepts version 0.1.0 commands.

## Required architecture

- Each feature owns `resource`, `service`, `repository`, `entity`, `dto/request`, `dto/response` and `mapper` where it has those responsibilities. Add `policy` or `strategy` for real rule variation and `importer` for external ingestion. Put reusable persistence, pagination, typed filtering and sorting, validation, and exception handling in `shared`. Create packages and abstractions when they have a concrete use.
- Resources handle HTTP, validate requests and delegate to services. Services own business rules, authorization, orchestration and transaction boundaries. Repositories own persistence and queries. Entities model persisted state and relevant invariants. DTOs define boundary contracts. Mappers transform representations. Importers read, deserialize and adapt external inputs, then hand typed data to the service.
- Resources never access repositories. Repositories never depend on services. Keep feature ownership explicit and dependencies acyclic. Use typed domain models. Limit flexible JSON to integration boundaries and explicitly validated metadata.
- In blocking Quarkus, use Hibernate ORM repositories implementing `PanacheRepositoryBase<T, ID>` and inherited CRUD for routine operations. Evaluate each read, write, import and bulk path. Register and verify justified exceptions for native SQL, JDBC, `PreparedStatement` and other deviations from Panache. Preserve identifiers, transaction semantics, locking, idempotency, consistency and data history.
- Verify real dependency, responsibility and persistence changes. Renamed classes, JDBC moved behind a new interface, unused Panache repositories and green compilation alone fail as evidence of structural improvement.

## Workflow

1. Read applicable repository instructions. Inspect the actual stack, build, dependencies, service calls, persistence (including startup jobs and importers), schema/migrations, API consumers, production content sources and tests. Trace representative entry points through the database or external boundary. Record paths and behaviors before changing them.
2. Use the selected mode:

   | Mode | Result |
   | --- | --- |
   | `audit` | Evidence-based findings ranked by impact, with applicable gaps and SQL exceptions. |
   | `preview` | Current vs proposed architecture, package tree, layer and data relationship diagrams, complete representative code, reuse assessment, proposed logical model, incremental migration, risks and acceptance criteria. Label observations and proposals. |
   | `plan` | Ordered vertical slices with dependencies, scope, migration, compatibility and verification per slice. |
   | `apply` | Implement authorized structural changes in tested end-to-end slices and evaluate the acceptance gate. |
   | `verify` | Inspect existing work and exercise relevant tests in isolation. Trace actual call paths to detect superficial changes, violations and regressions. Apply the acceptance gate without editing source. |

   Keep audit, preview and plan read-only for the analyzed project and its data. Use isolated build/test resources for apply and verify. Keep compatibility by default, honor scope, and identify deferred work. Local implementation authority covers local changes within scope. Deployment, production data changes and irreversible operations require separate authorization.
3. Report effective scope, evidence and applicable gate statuses, exact verification commands and results, exceptions, compatibility and data impact. An applicable failure or unverified mandatory criterion blocks completion in `strict`. A verified exception is reported explicitly.

## Reference routing

- [Modular architecture](references/architecture.md) for physical layout, dependency rules and pattern selection.
- [Quarkus persistence and REST](references/quarkus-rest.md) when the stack is Quarkus. Open [the complete Quarkus slice](references/quarkus-example.md) for preview or implementation examples.
- [Delivery and verification](references/delivery-gates.md) for acceptance, structural evidence, exceptions and migrations. Use the checklist in every mode and apply its completion rules in apply and verify.
- [Morfiva](references/morfiva.md) for Morfiva or an explicit profile request. Open [server content ownership](references/server-content.md) when working on authoritative content, consumer cutover or offline behavior.
