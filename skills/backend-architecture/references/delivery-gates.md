# Delivery and verification

## Baseline and staged delivery

- Record branch/status and existing changes, actual stack and non-secret runtime configuration. Use synthetic fixtures and isolated test resources. Capture API samples, query behavior, IDs, counts, digests, history and failure semantics where relevant.
- Enumerate in-scope entry points (including scheduled jobs, imports and startup hooks), dependency edges, layers and persistence operations. Compare baseline to target per entry point using paths, symbols, example code and evidence of execution. Locate pre-existing failures and separate them from introduced regressions.
- Prioritize data loss, safety, security and broken behavior. Deliver one vertical slice at a time, with characterization, mapping, repository, service, boundary and tests as applicable. Keep existing migrations and contracts unless the request authorizes their evolution.
- For preview, include current and target dependency/data diagrams, a physical package tree, working-size code for a representative slice, replace/reuse decisions per persistence operation, a candidate logical model aligned to observations, staged rollout/rollback, risks and the evidence required to pass. For plan, schedule those decisions and checks by dependency and risk.

## Mandatory checklist

Evaluate each row within the effective scope. All applicable rows are mandatory in strict mode. Use existing project checks where available and choose regression tests that exercise changed behavior. Compile and test using the project's actual tooling and dependency versions.

| ID | Acceptance criterion | Required evidence |
| --- | --- | --- |
| A01 | Physical feature and layer separation, including request/response DTO packages and shared infrastructure | Package paths and source declarations for roles present. Flag mixed responsibilities, empty scaffolding and missing used shared capabilities. |
| A02 | Legal dependencies and actual entry points | Imports/dependency checks and representative call chains. Trace Resource → Service → Repository and Importer → Service → Repository through indirect calls. Check forbidden imports, cycles and cross-feature repository access. |
| A03 | Services own business rules, decisions and authorization | Rule, policy and guard methods with tests for success and refusal. Verify resources, mappers, repositories and importer adapters delegate rules to the appropriate owner. |
| A04 | Effective reuse of framework CRUD and query infrastructure | Call sites using inherited CRUD and shared pagination/filter/sort. Check for SQL, wrapper or mapping reimplementations and duplicated validation. Identify actual consumers before accepting a base repository. |
| A05 | Panache on normal compatible Quarkus paths | Repository declarations with actual ID types and before/after operations reached at runtime. Cover normal reads/writes, bulk and startup/import. Map each bypass to the exception register. |
| A06 | Justified native SQL/JDBC and other Panache exceptions | Per-operation register and runtime tests. An undocumented, weakly justified or unverified exception blocks strict acceptance. |
| A07 | Typed models and contracts | Request/response, domain and import types. For flexible JSON, cite the boundary/schema validation and a rejection test. Search for generic containers carrying core domain state. |
| A08 | Transaction and concurrency semantics | Service transaction boundary and propagated failures. Verify atomic rollback, lock/upsert or optimistic conflict behavior, retries and idempotency where relevant, with real engine tests for database-specific behavior. |
| A09 | Duplication removed at the source | Compare repeated operations, mapping and infrastructure before/after. Show consolidated call sites or explain remaining legitimately distinct behavior. |
| A10 | Controlled method and class complexity | Identify concrete hotspots and use project thresholds when defined. Show responsibility/branch improvements and examine coupling and testability of changed code. |
| A11 | Safe queries and access | Bound parameters, allowlisted fields/operators, size limits, stable ordering, access predicates and test coverage for invalid values, unauthorized access and cross-user reads/writes. |
| A12 | Compatible REST contracts | Before/after route, payload, validation, errors, statuses, access, pagination and ordering evidence. Run contract or consumer tests and compare OpenAPI where available. Cite approved versioning or compatibility path for changes. |
| A13 | Data integrity and history | Constraints, migration diffs, representative prior-data and fresh-install fixtures, stable IDs/revisions, row/digest reconciliation and old attempts/progress checks where relevant. Test repeat startup and rollback/recovery paths where applicable. |
| A14 | Production mock content removed after cutover | Production consumer/build paths use the server contract; test online, error and offline behavior. Keep fixtures and verified versioned caches. Mark in-scope migration pending when production fallback remains. |
| A15 | Behavioral test coverage and build | Exact commands, environment/profile and observed results. Show meaningful coverage of changed rules, persistence integrations, compatibility and applicable failure paths. Record skipped checks and pre-existing failures with impact. |

Use one status per row. If a row contains both a known failure and missing evidence, mark it **FAIL** and list what remains unverified.

- **PASS** — the applicable criterion is met and supported by evidence.
- **EXCEPTION** — the relevant rule explicitly permits a documented deviation and its claims were independently checked against code or runnable tests. SQL/persistence deviations also require the register and runtime evidence below. Identify affected rows and operations. If the same row contains a failure or missing evidence elsewhere, use the blocking status and list the exception separately.
- **FAIL** — a requirement is unmet or a regression is observed.
- **UNVERIFIED** — evidence is missing, a mandatory test could not run, or an existing failure prevents a reliable check.
- **N/A** — demonstrably unrelated to the effective scope or the actual feature. Explain why. A source excerpt, temporary deferral or missing environment does not make the unseen parts of a requested feature inapplicable. Mark those rows **UNVERIFIED** unless the user explicitly limits the review to the represented slice.

In strict apply or verify, any applicable **FAIL** or **UNVERIFIED** means **not accepted**. Report **accepted with exceptions** only if every other applicable row passes and every exception is named in the result. Use **accepted** when applicable rows pass and no exceptions remain. Use the same checklist for read-only assessment without implying an implementation has been delivered. Name exactly what a pass covers. An accepted slice does not certify untouched modules or a pending end-to-end migration.

## Persistence exceptions

For each retained or introduced runtime native SQL statement, JDBC/PreparedStatement operation, or bypass of Panache on compatible Quarkus, record:

1. Operation, entry point, file/symbol, engine/version and proposed or retained technique. Group statements only if the same technical reason and evidence applies to each listed statement.
2. Invariant or measured constraint and evaluated alternatives, including applicable Panache/ORM, JPQL/Criteria, locking, batching and available native APIs. Cite specific semantic gaps, query plans or representative measurements as appropriate. Legacy use and ease of copying are insufficient.
3. Containment boundary and tests for SQL bindings, transaction enlistment/rollback, synchronization with the persistence context, compatibility, contention/idempotency, and performance where they justify retention.
4. Outcome, residual risk and any condition that would make the exception removable. Link the record to code or project architecture notes when available and reproduce its decision in the final gate evidence.

Keep justified native work within the persistence boundary. Audit/preview can identify candidate exceptions. Strict acceptance requires executed verification for database-specific behavior on the target engine. A green build or an unused Panache repository cannot validate a runtime bypass.

## Flyway and data transition

1. Inspect actual migration history, keys, constraints, indexes, seed order and consumer versions. Define pre/post checks for IDs, counts, uniqueness, orphan records, catalog digest and history. Use isolated fixtures representative of deployed shapes.
2. Expand with compatible tables/columns/indexes or optional relationships where needed. Retain applied migrations. Use Flyway and application mapping/schema validation, with environment-specific configuration.
3. Backfill deterministically and idempotently. Document legacy-to-new key/placement mapping, validation and error/locking behavior. Reconcile counts and new writes across rollout. Verify a clean install and upgrade with pre-existing data.
4. Transition with compatible reads/adapters and coordinated consumer rollout. For dual writes, specify atomicity and reconciliation. Test previously cached/offline clients and define recovery steps preserving writes.
5. Contract only with separate authorization and evidence of client migration, backups/restore and data reconciliation. Document the compatibility rollback or forward fix. Perform tests on disposable resources.

## Final evidence

Report mode/profile/scope and outcome, then findings with exact paths or method names, changed artifacts, gate statuses and exceptions with reasons. Include commands and pass/fail/skipped results, API/data/consumer impacts, residual risks and unresolved verification. Distinguish proposed work, local application and observed runtime behavior.
