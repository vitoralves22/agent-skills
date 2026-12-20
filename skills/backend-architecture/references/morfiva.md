# Profile: Morfiva

Use on Morfiva or a request explicitly selecting this profile. The backend is the source of truth for educational content, publication, learning policies and student records. Start with repository, schema, data and consumer evidence. Preserve existing features and student history. Apply the [content cutover workflow](server-content.md) and [strict delivery checklist](delivery-gates.md).

## Domain model: reusable content and versioned learning paths

Separate learning content, curriculum, assessment, identity and progress. Start with existing normalized catalog tables and evolve incrementally. A possible logical model:

```text
Track 1 ---- * TrackVersion
TrackVersion 1 ---- * CurriculumNode (optional parent within same version)
TrackVersion 1 ---- * TrackContentPlacement * ---- 1 ContentRevision
                                      |
                                      +---- optional CurriculumNode
ContentItem 1 ---- * ContentRevision
ContentRevision 1 ---- 1 typed payload (lesson, pill, question, challenge, ...)
TrackVersion 1 ---- 0..* AssessmentDefinition/Policy
AssessmentDefinition * ---- * eligible ContentRevision
AssessmentAttempt * ---- 1 AssessmentDefinition/version snapshot
Enrollment/Progress * ---- 1 TrackVersion (and relevant placements/revisions)
StandalonePublication * ---- 1 ContentRevision (no track required)
```

This is a candidate conceptual ERD. Validate cardinalities, ownership and lifecycle against actual content, existing constraints, APIs and imports before proposing DDL. Preserve IDs/slugs and published versions, and reuse current entities/tables when semantics fit. Resolve section vs hierarchy, separate standalone publication and revision reuse from evidence. A preview must show the observed schema beside the candidate and explain the compatibility and backfill implications.

- **Track**: stable curriculum identity; configurable type/category and availability. Candidate types CERTIFICATION, CONTEST, COURSE or SKILL only if requirements support them. A track may have no official exam; do not force every type to have exam code/duration or fixed subject weights.
- **TrackVersion**: published curriculum revision with stable ID and integrity constraints. Draft/published/archived or existing lifecycle; active vs upcoming tracks distinct from unavailable underlying content. Map path identity/key (trackId, version), digest/content reference and timestamps. Published revisions immutable; corrections via approved policy/version, not overwrites that break attempt history.
- **CurriculumNode**: ordered module/subject/topic hierarchy; reuse current catalog_subject and catalog_topic initially instead of a generic tree if no arbitrary nesting requirement. Parent/order scope and uniqueness checked; forbid cycles and cross-version parent references if using hierarchy. Topics may carry exam weights only where needed.
- **ContentItem / ContentRevision**: stable identity, immutable published revision, discriminator, title, status and controlled typed payload. Place a revision into zero/many curriculum contexts with order, optional prerequisites/role; content can be discovered standalone via separate visibility/publication rules or explicit standalone relationship. Do not fake a track just for a standalone pill/challenge. A placement pins exact revision so edits cannot retroactively change published versions. Manage duplicate placement policy, language and prerequisites deliberately.
- **Typed payload**: prefer relational columns/tables for identity, references, access, ordering, public search and governed data. Use relational subtype/composition for lessons, pills, questions, challenges as warranted. JSONB only for bounded validated type-specific metadata (e.g. rich content blocks/validated goals); schema-version payload format, enforce discriminator and validate. Avoid EAV, unbounded JSON blob, many nullable type-specific columns, unnecessary inheritance or a single catch-all mega-entity. Preserve author/source/references and content ownership. Allow adding new content types without forcing a new backend module per track.
- **Assessment**: optional per track/version; separate configurable policy (duration, question count, eligibility, scoring, pass threshold when applicable) and assessment definition. Keep question options ordered, correct answers/explanations/validation private until authorized review. Distinguish practice, timed simulated exam and other exercises; only use Strategy/registry for genuinely varying grading or type policies. A student attempt must pin version/policy/question revisions or tested immutable snapshots. Never recompute historic result with updated questions.
- **Questions and challenges**: inventory supported question and challenge types with their answer, submission and feedback contracts. Possible types include multiple choice, ordered responses and practical challenges. Model only supported variants. Version grader inputs with the corresponding revisions and validate discriminator/payload combinations before publishing.
- **Learning/progress**: user-owned enrollment, attempts, answer submissions, review scheduling, adaptive/fixation decisions, progress, evolution phases and completion rules in services/policies, not client authoritative. Maintain old student progress and offline idempotency. Consider content shared across tracks: choose explicit progress semantics (placement-level vs content-level) and migration before dedup; do not merge history implicitly.
- **Morfiva Lab/Play**: server decides available lab/game definitions, track association, exercise goals and scoring/validation policy; UI owns terminal/game interaction, rendering and non-authoritative local simulation. Avoid sending private answers or executable arbitrary code/commands; distinguish public lab instructions from hidden grader policy. Support standalone practice only as published/authorized content. Do not remove offline practical interactions as a side effect.
- **Offline sync and history**: keep versioned cached content and pending student operations through upgrades. Use principal-scoped operation IDs for deduplication, explicit conflict rules and server-side authorization and reconciliation. Test that replay against old content revisions preserves attempt meaning, review schedule, and completion. Report separate placement and global progress where the product supports both.

Illustration, not fixed DDL: Linux Essentials may have exam policy + subjects/topics + lessons/pills/questions/terminal challenges; a public contest track can have multiple subject sections with different policies; an exploratory skill/course can have lessons and projects with no exam policy; a standalone pill can be discoverable outside any track, and the same pinned content revision may be reused in several published tracks. Upcoming or unavailable tracks remain represented without becoming accessible.

## Catalog code and preservation

Inspect modules named catalog, assessment, identity and release if present. Specifically review CatalogImporter, CatalogBundle, CatalogRepository, CatalogResource, CatalogDtos, AssessmentStore, Grading, LearningResource, OfflineSync, SyncResource and tests if available. Do not assume these names are still current.

When present, inventory repeated JDBC CRUD and row mapping alongside ordered reads, pagination, string IDs/version keys, per-track locking, digest comparison and rollback. Confirm which behaviors the repository actually implements. Preserve ordered subjects/topics/options, validated metadata, prerequisites, foreign keys and source digests. Check composite PKs such as `version_id + id` and map existing keys with `@EmbeddedId` or `@IdClass` where suitable.

Suggested first slice (adapt after audit):
1. Characterize existing Track/Version list/read, errors, order and access; record existing payloads and offset conventions.
2. Introduce mapped entities or read projections for the simplest catalog table(s) and Panache repositories. Add service and dedicated mapper, keep CatalogResource contract. Compare current and new responses/data on isolated PostgreSQL fixtures; no schema change if not needed.
3. Migrate routine child reads, projections and CRUD to Panache. Use the exception register for any justified specialized SQL, with an alternatives assessment and targeted runtime tests. Bound question queries and keep answer keys out of public read paths.
4. Trace startup adapter → typed importer → import service → repositories. Put source I/O and shape validation in the importer and cross-reference validation, version/digest decisions and the write transaction in the service. For each normal insert, lookup and update, evaluate inherited Panache operations and meaningful batch reuse. Follow the active path into locking and bulk helpers to find hidden JDBC. Keep authored seed inputs on the server and verify Flyway ordering, first boot, upgrade and concurrent replicas.
5. Implement generic optional exam policy and reusable content only after mapping actual current schema and all consumers. Remove exam code/version constants from generic use cases; retain correct existing Linux Essentials 010-160 policy values via explicit validated versioned data, migration/backfill or import configuration, not literal values copied across all versions. Inspect current defaults/backfill behavior (the sample updates 60 minutes and 40 questions for one version); preserve effective policy unless a product change is approved. Add tests for a non-exam track, second exam policy, standalone item and reused content revision.
6. Expand to other service modules one bounded slice at a time. Inspect assessment, adaptive/review/evolution, offline sync and identity; preserve scoring semantics, account caps, ownership, session behavior, admin permissions, and existing identity provider configuration.

### Import invariants

- Strictly validate typed input (required fields, supported values, cross-references, duplicate logical IDs, missing keys, positions, option/answer integrity, digest). Do not silently turn missing values into empty strings/0 through permissive JSON accessors.
- Preserve idempotency: same track/version + same digest => no additional rows; same version + different digest => explicit conflict; serialize concurrent imports of the same track; DB unique/foreign-key constraints enforce identity. Use proven lock/upsert/native PostgreSQL SQL where useful, never check-then-insert without concurrency protection. Use explicit column lists and verify row counts/results.
- One atomic bundle import including child rows; a failed child rolls back the whole mutation. Keep exam policy repair/default initialization atomic and data-driven. Ensure logging after successful commit or clearly distinguish pending writes from committed state. Handle failed startup/import according to existing operational contract; don't silently skip invalid data.
- Test first empty startup, repeated identical imports, divergent digest, same track concurrent cases, independent tracks, invalid references, partial failure/rollback, migrations before import and upgrade with pre-existing catalog. Run with real isolated PostgreSQL. Ensure replicas cannot publish partial content.
- Do not change Flyway history, delete existing content/attempts, or mutate published catalog version IDs/digests in place. Plan how legacy content endpoints continue functioning as new model evolves.

## Target feature split (illustrative)

```text
com.metamorfose22.morfiva/
  catalog/      resource, service, repository, entity, dto/request, dto/response, mapper, importer
  assessment/   resource, service, repository, entity, dto/request, dto/response, mapper, policy
  learning/     service, resource, repository, entity, dto/request, dto/response, mapper, policy
  identity/     resource, service, repository, entity, dto/request, dto/response, mapper
  sync/         resource, service, repository, dto/request, dto/response, mapper
  release/      ...
  shared/       paging, error, persistence, validation
```

Do not split learning/sync packages merely to match the diagram. Decide by observed ownership, dependencies, and effort. Preserve current endpoint URLs, CORS, Keycloak, test bootstrapping, PWA, and release process.
