# Parameter contract

Accept a single optional YAML mapping after the skill invocation or equivalent natural language. Keys and enum values are lowercase and case-sensitive in YAML. Overlay explicit values on defaults. A clear, parameter-free implementation request selects `apply`. When a parameter conflicts with an explicit instruction or another parameter, explain the conflict before doing dependent work. Reject unknown and duplicate keys, invalid types, unknown values and unresolved feature targets. Ask only when intent or scope cannot be determined from the request and repository.

| Parameter | Valid values | Default | Effect |
| --- | --- | --- | --- |
| `profile` | `auto`, `quarkus-rest`, `morfiva` | `auto` | Detect Morfiva from repository evidence, then detect Quarkus REST, otherwise use the stack-neutral architecture. Explicit profiles select their references. If the named framework is absent or incompatible, report the mismatch and use safe stack-neutral analysis without changing frameworks. |
| `mode` | `audit`, `preview`, `plan`, `apply`, `verify` | `audit` | Explicit mode controls deliverable and write permissions. `verify` may run builds and tests in isolation. Explicit `mode: apply` or a clear implementation request authorizes local work in the stated scope. |
| `scope` | `all`, a feature/module name, or a nonempty list of names | `all` | Accept YAML lists or comma-separated names. `all` includes all backend features and their relevant consumers within the analyzed project. Named scope includes required shared code and consumers included in the request. Honor an explicit narrower slice and report gaps that prevent broader claims. |
| `architecture` | `layered-modular` | `layered-modular` | Target a modular monolith with feature ownership and responsibility layers. Analyze existing distributed boundaries without merging deployments as a side effect. |
| `enforcement` | `strict`, `advisory` | `strict` | `strict` applies the mandatory completion gate. `advisory` reports the same evidence and severity in audit, preview, plan or verify without issuing architectural acceptance. Reject `apply` with `advisory`. |
| `persistence` | `panache-first`, `panache-preferred` (legacy alias), `keep-existing` | `panache-first` | Use Panache Repository for compatible Quarkus ORM work, including eligible import/bulk operations. `keep-existing` preserves the requested persistence technology during the operation. On other stacks use their established persistence framework and inherited capabilities without introducing Panache. |
| `native-sql` | `justified-only` | `justified-only` | Register and verify every retained or introduced native SQL/JDBC/PreparedStatement operation in the evaluated scope. Flyway DDL, data migrations and offline diagnostic scripts are reviewed as migrations or diagnostics. Application runtime queries in imports and startup jobs are covered. |
| `package-organization` | `feature-layered` | `feature-layered` | Require physical feature and responsibility packages for roles present in each evaluated feature, plus a shared infrastructure boundary. |
| `domain-model` | `typed` | `typed` | Require typed API and domain contracts, typed import data after adaptation, and explicitly validated flexible metadata. |
| `crud-reuse` | `required` | `required` | Reuse framework CRUD and shared query infrastructure. Use `BaseRepository<T, ID>` for demonstrated common repository behavior beyond framework CRUD. |
| `refactor-depth` | `structural` | `structural` | Follow actual call paths and require changes to their responsibilities, dependencies and/or persistence where a gap exists. A compliant baseline can be verified without churn. |
| `api-contract` | `preserve`, `evolve` | `preserve` | Preserve deployed interfaces and behavior unless explicitly requested. `evolve` allows proposed changes and implementation of accepted compatible changes or a separately approved versioned transition. |
| `migration` | `none`, `additive`, `planned` | `additive` | `none` bars new schema and data migrations. `additive` permits compatible expansion and verified backfill in apply if needed. `planned` also allows documenting destructive or incompatible contraction for separate authorization, with the same limits on execution. |
| `content-authority` | `server`, `keep-existing` | `server` | Target backend-owned content/rules when applicable. `keep-existing` leaves current source ownership and consumer wiring in place. Record any gap against the Morfiva target. |

The single-valued options name the supported architecture contract and can be omitted together. Existing commands retain their keys, mode meanings and explicit scope. `panache-preferred` normalizes to `panache-first`; the stricter gate still applies. An implicit or explicit `profile: morfiva` uses the same defaults.

`keep-existing` for persistence or content limits what apply can change. It does not turn an unmet applicable criterion into a pass. A retained Quarkus operation must still either use Panache or meet the [exception criteria](delivery-gates.md). Morfiva content cutover remains pending if runtime production content is still mock-backed. If `migration: none`, a preserved contract, or narrower scope prevents a compliant change, complete independent in-scope slices, then record what blocks acceptance or the broader rollout. No option changes production systems or grants authorization beyond the request.

## Invocation examples

Current command for a read-only Morfiva preview:

```text
$backend-architecture
profile: morfiva
mode: preview
scope: [catalog, assessment]
```

Current command for an expressly requested structural refactor:

```text
$backend-architecture
mode: apply
profile: quarkus-rest
scope: catalog
migration: none
```

Version 0.1.0 invocation accepted by version 0.2.0:

```text
$backend-architecture
mode: verify
profile: morfiva
scope: all
persistence: panache-preferred
api-contract: preserve
migration: additive
content-authority: server
```
