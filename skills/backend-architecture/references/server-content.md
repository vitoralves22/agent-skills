# Backend-authoritative content and client cutover

## Classify data, not just files

Inventory front and back (Angular services/stores, TS constants, JSON/assets, localStorage/IndexedDB/service worker, test fixtures, backend endpoint/seed/data files). Identify each authoritative source, consumers, ownership, security and update paths. Classify:

| Category | Target |
| --- | --- |
| Domain/catalog content, track types/availability, lessons, pills, practice definitions, exam rules | Server-owned data, versioned publishing/import; API exposes authorized view |
| User progress, grading, adaptive and review schedule, allowed actions, entitlements | Server-authoritative logic and storage; browser displays/optimistically stages with reconciliation where needed |
| Styles, theme, local UI state, translated UI labels, layout, client interaction logic | Remain in frontend; not every string belongs in the DB |
| Offline content/progress cache | Versioned projection from trusted API; queued changes with idempotency; clear private cache on logout/user switch per policy |
| Unit/integration fixtures and mock HTTP in tests | Keep isolated to tests/dev; prevent inclusion/fallback in production bundle |
| Authored seed data and import manifests | Backend-side versioned inputs (or editorial systems), validated and idempotent; database/runtime service becomes authoritative after successful import |

Do not classify domain text as mock solely because it is a JSON source; check whether source is authoritative and change paths. Do not remove seed/import data if it is the reproducible content source. Store content in appropriate persistent backing service; avoid a giant Java class or endpoint hardcoding all content. For client presentation copy, keep frontend responsibility.

## Cutover workflow

1. Create matrix per content/rule: source path, runtime consumers, current contract, target API, migration, offline requirement, safe removal condition, owner/authorization.
2. Define public read DTO with stable IDs, revision/publication, order and necessary metadata, and private/admin DTOs if justified. Avoid returning grading keys, hidden answers, private goals, user-specific data or unpublished assets. Document active/inactive behavior and loading/empty/error states. Protect rich text/HTML and links against XSS/unsafe URLs; validate on ingestion and render safely; do not trust arbitrary embedded HTML/scripts.
3. Add or extend version-compatible endpoints, backfill/seed with actual data, validate counts, IDs, ordering, references, locale, policy and content parity. Establish server-side decision for user-specific writes; use auth and ownership checks.
4. Update consumer only when in scope; use API client typed contract/adapter, request cache/dedup as needed, and runtime errors surfaced with retry. No silent fake content fallback on server failures. Keep layout, theme (including light/dark), navigation and product behavior unchanged unless explicitly requested.
5. Preserve support for previously cached versions and offline queue, including local result display as tentative where appropriate. Cache keys include identity where relevant + catalog/revision/schema version. Reject or reconcile outdated writes using documented rules; dedupe unique operation ID per principal; check causal version and conflict semantics. Public versioned content can be cached with appropriate HTTP cache/ETag; do not publicly cache personalized/secure responses. Authentically authorize any offline sync at server reception. Never ship answer keys/private grader or rely on client-computed score as authoritative, including offline mode; if offline immediate feedback needs answers that violate exam policy, design explicit separate public practice behavior or report product decision.
6. Validate both online and offline, no-network, API partial failures, loading, empty, old-cache upgrade, logout/user switch, inactive/published status and end-to-end behavior. Only then remove dead production mocks/static content; isolate fixtures to tests. If the frontend is out of scope, leave consumer cutover as pending and keep a compatibility adapter; don't falsely claim content migration complete.

Server-first does not imply online-only or unnecessary RPC for visual interactions. Preserve client responsiveness, theme/state, accessibility and privacy.
