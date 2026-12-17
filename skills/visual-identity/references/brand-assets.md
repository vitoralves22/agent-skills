# Brand asset families

## Inventory before production

Trace source artwork through generated files and shared references to its actual placements. Check only roles present in the project. Record each role, editable source, approved variant, consumers, rendered sizes, themes, rights and distinctive traits (outline, proportions, markings, lettering or material). Identify dependencies outside scope without changing them.

These are internal responsibilities, never required invocation fields. Inspect each representation separately at its actual rendered size.

| Asset role | Decision |
| --- | --- |
| `logo-mark` | Keep approved symbol geometry, wordmark spacing and clear space. A realistic style does not replace the logo with a complex illustration. |
| `hero`, `mascot`, `illustration` | Use detail where space permits. Preserve focal features through mobile crops, poses and simplifications. |
| `icon`, `app-icon`, `favicon` | Check navigation glyphs, platform and PWA masks and the smallest silhouette. Prefer approved simplified variants over scaled photographic art. |
| `achievement` | Distinguish reward tiers at badge size without losing the shared motif or relying on color alone. |
| `decorative-background` | Preserve clear reading and interaction areas at every crop. |
| `authentication-branding` | Check form surfaces, themes and loading constraints. Isolate variants from shared masters. |
| `social-preview` | Check sharing crops and embedded type at the destination aspect ratio. |

Treat these as a family. Carry distinctive silhouettes, proportions, visual language and color relationships across sizes, poses and materials. Do not create absent roles by default or shrink a detailed hero indiscriminately. Reuse approved size variants. A new silhouette or replacement of a distinctive feature needs an explicit transformation and approval. An in-place change inside a fixed image box can still violate brand geometry or scope.

## Select the treatment

Use the selected entry in [asset profiles](../assets/asset-profiles.yaml) (schema 1, profile key is the ID). Apply the style to eligible representations, adapting detail to the role. Style alone grants no new color, motion or layout permissions. With style `preserve`, retain existing geometry even if colors or motion change. If a motion request would require redrawing the source, surface that conflict.

- `preserve` keeps existing color bindings and earlier scoped brand, accent and target-override behavior. Preserve unassigned regions.
- `natural` protects intrinsic or original colors from palette changes.
- `adaptive` maps identified editable regions to resolved brand or permitted accent tokens per theme.
- `hybrid` retains natural colors, shading, textures and material response while adapting selected details.

Map each target to a real region or role before applying overrides. A specific override wins within eligible regions. Flag conflicts such as a forced tint on a protected natural surface. Never apply indiscriminate filters, replace all matching pixels or sacrifice anatomy, light, legibility or recognition. Compare the result on actual backgrounds.

## Prepare articulated assets

Before implementing articulation, inventory the original, reference silhouette, static base, moving parts, pivots, parent hierarchy, depth order, masks, transparency, overlap zones and independent decorative elements. Give every visible region a single explicit owner (`static`, `articulated`, or `decorative`). Distinguish intentional joint overlap from duplicate visible anatomy.

1. Clean static and parent layers outside declared joint overlap zones. Hide each moving layer and inspect the uncovered area for duplicate source pixels, residual outlines, semi-transparent fringes and cutout debris. Reconstruct missing underlying material where authorized rather than leaving frozen moving fragments behind.
2. Inspect alpha channels, connected components and cutout masks. Every structural (`static` or `articulated`) layer must remain free of unintended disconnected islands—never dismiss a small extremity or speck by size alone. Declare legitimate floating accents (such as particles or sparkles) explicitly as `decorative` layers or `decorative_regions` so automation and reviewers distinguish them from structural defects.
3. Verify cutout masks leave neither leaked pixels outside the mask nor missing silhouette regions against the reference, and produce no detached slivers along mask boundaries. Keep exported layers on shared canvas dimensions or record exact trimmed offsets so pivots stay aligned in one coordinate space.
4. Run [the asset integrity validator](../scripts/validate_asset.py) (zero external dependencies, read-only unless `--zoom-dir` is passed), e.g. `python3 scripts/validate_asset.py --base base.png --moving part.png --decorative accent.png --reference full.png --zoom-dir /tmp/inspect` during preparation or with a full rig manifest JSON once motion is defined. Inspect the generated exposed base and magnified (`--zoom-dir`) seam crops, repair every reported defect at the source and re-run until clean before tuning movement.

## Articulated asset integrity

For each connected part, bind it hierarchically to its `parent` so dependent extremities inherit their parent's world transform rather than tracking it as unparented siblings. Align `pivot` and `attachment` points in a common coordinate space, verify they rest on opaque geometry and preserve sufficient opaque overlap behind the joint so full rotation never opens a transparent seam gap.

Check front-to-back order, depth, perspective, masks, clipping boundaries and container overflow across the full motion range—including intermediate sub-keyframe poses, maximum amplitudes and cycle boundaries. Expand clip or container margins rather than letting extremities slice off at peak amplitude, and never hide a disconnection by cropping the subject, enlarging the UI or lowering artistic fidelity.

Verify the assembled asset [in motion](motion-design.md#articulate-the-subject) with automated rig/raster checks and enlarged joint inspection at every relevant size. A connected rest pose alone cannot establish integrity.

## Produce and reuse

1. Inspect available formats, layers, animation sources, build pipeline and dependencies. Prefer existing SVG or vector illustrations, transparent PNG/WebP, layered images, sprites, canvas, declarative animation, 3D models or optimized video according to the environment. Adapt vectors for precise geometry, retouch raster sources for texture and prepare layered variants for articulation. Consider 3D modeling only if the views and material response warrant it. Use the least costly approach that achieves the approved result.
2. If sources fall short, name the missing capability. Check which image generation or transformation tools are actually available and authorized for these inputs and this mode. Use them where appropriate for review. Respect data permissions, provenance, licensing and usage rights. Use supplied references for atmosphere and composition within permissions. Never substitute arbitrary web images. Require rendered evidence before claiming photorealism.
3. If production is unavailable, provide a brief per missing variant with reference and distinguishing traits, pose, material, lighting, editable regions, layer boundaries, aspect ratio, rendered sizes, transparency, formats, theme needs, static fallback and acceptance checks. Offer viable alternatives with explicit fidelity tradeoffs. Keep unmet deliverables pending approval. Never silently lower fidelity or claim visual approval from a specification.
4. Keep review artifacts in an authorized temporary review location outside application files. Identify each candidate by role, source revision, effective settings, file or stable reference, content digest and approval status. Include generation inputs and tool/model version when available. Never regenerate solely to reproduce a reviewed file. Keep approved deliverables and provenance in the owning project during apply, never in this skill.
5. Track file identity by hash or equivalent, effective settings and input revisions, and evidence of rendered quality separately. A matching hash proves only file identity. Compare variants, placements and rendering with the approved proposal. Reuse identical files and preserve matching consumers. If an approved file is missing or changed, recover the original or obtain approval for the replacement. Keep tracking metadata outside the strict identity YAML unless the project already has a separate supported record.
