# Modular architecture

## Physical layout and dependency rules

Use a package per business boundary and packages inside it for responsibilities present in that feature. A logical shared module can be a top-level package in the same build artifact. Use a separate build module only when justified by a real dependency boundary.

```text
com.example.application/
  catalog/
    resource/
    service/
    repository/
    entity/
    dto/
      request/
      response/
    mapper/
    importer/
  assessment/
    resource/
    service/
    repository/
    entity/
    dto/
      request/
      response/
    mapper/
    policy/                      # or strategy/ for real behavioral variation
  shared/
    persistence/
    paging/
    validation/
    error/
```

A feature with a single entry point, no external input, or only reads needs packages for its actual responsibilities. The tree shows the target boundaries. Shared code is domain-neutral, has real consumers and has no dependency on feature code. Consolidate infrastructure responsibilities as the feature uses them.

```mermaid
flowchart LR
    HTTP[HTTP client] --> R[Resource]
    Source[External source] --> I[Importer]
    R --> S[Service]
    I --> S
    S --> P[Repository]
    S --> M[Mapper]
    S --> Policy[Policy or Strategy]
    P --> E[Entity or persistence projection]
    P --> DB[(Database)]
    P --> Shared[Shared query and pagination infrastructure]
```

| Layer | Owns | Dependency constraints |
| --- | --- | --- |
| Resource | HTTP routing, request binding and validation, identity context, status, headers and delegation | Uses service entry points and boundary DTOs. No repository access, persistence entities in responses, or business decisions. |
| Service | Use cases, authoritative rules, authorization, orchestration and transaction boundaries | Uses repositories, mappers and domain policies. Calls another feature through its exposed service/API. Never returns a managed entity as a REST contract. |
| Repository | Writes, queries, locking primitives, persistence projections and bindings | Uses persistence entities and shared persistence. No dependencies on services, resources or HTTP contracts. No authorization decisions or use-case commits. Implements query constraints supplied by the service. |
| Entity | Persisted state, relationships and local invariants | Uses domain types. No transport, service or importer dependencies. |
| DTO | Separate request and response contracts | Contains only contract fields and supported validation. No managed relationships or persistence logic. |
| Mapper | Transformation between domain, persistence projections and contract types | Pure mapping. No I/O, authorization, transaction management or business decisions. |
| Importer | Reading a source, deserialization, format validation and adaptation to typed input | Delegates to a service. The service owns cross-record/business validation, idempotency policy and atomic persistence via repositories. |

Check indirect access through helper and adapter calls as well as direct imports. Prevent cycles and cross-feature repository reach-through. Where a legacy public surface must coexist with the new design, retain a compatibility adapter and trace both old and new entry points. Use `JsonNode`, `Map<String, Object>` and equivalent generic payloads only during integration adaptation or for explicitly validated metadata with documented allowed fields/types. Typed business state and rules start at the service boundary.

## Pattern selection

| Pattern | Reference use | Evidence it earns its place |
| --- | --- | --- |
| Repository Pattern | Feature-owned persistence methods and inherited framework CRUD | Named custom queries express intent and use a real persistence boundary. |
| Service Layer | One entry point per business use case | Rule and transaction ownership are visible in the call graph. |
| DTO | Request and response types per contract | Field allowlists distinguish public data, accepted input and internal state. |
| Mapper | Explicit transformations | A pure mapper covers a real representation boundary. Reuse established mapping tooling if useful. |
| Exception Mapper | Central exception-to-HTTP translation | Typed, stable errors preserve status/body contracts and avoid sensitive output. |
| Specification | Composable typed predicates and operators | Reuse actual filter composition. A small typed input plus constrained predicates is sufficient for a simple query. |
| Strategy | Select behavior by domain type, such as grading | Behavior varies independently and selection validates the discriminator. |
| Factory | Construct valid aggregate/strategy when creation varies or has several contextual invariants | Rules for creation would otherwise be repeated or partially applied. |
| Adapter | Normalize import, external integration or legacy API formats | The boundary decouples formats or contracts and yields typed inputs. |
| Dependency Injection | Inject required dependencies using CDI or the existing framework | Constructors expose actual collaboration and allow isolated tests. |

Prefer concrete classes and existing building blocks. Introduce interfaces, registries, specialized policies or factories when there is an actual boundary or supported variation. Evaluate method and class complexity by cohesion and concrete branches, duplicated decisions, transaction crossings and coupled responsibilities. Use repository thresholds where present and cite the specific hotspot when work remains.
