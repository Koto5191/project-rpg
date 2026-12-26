# Shared-pair exhaustiveness audit plan — v146 stage 2

## Purpose

Determine whether the existing 232,343 index-shared face pairs are exhaustive when “shared” is defined geometrically by an identical vertex coordinate, including cases where the two faces use different vertex indices at the same coordinate.

Stage 1 enumeration was implemented in v145 and stage 2 geometric classification in v146. This document does not change the OBJ, vertices, faces, or shape.

## Definitions

- **Index-shared pair:** two distinct faces that contain at least one common vertex index. The existing scoped result is 232,343 pairs: 176,318 sharing one index and 56,025 sharing two indices.
- **Coordinate-shared pair:** two distinct faces whose sets of vertex coordinates have at least one exact coordinate in common. The vertex indices may differ.
- **Coordinate-only pair:** a coordinate-shared pair that is not index-shared. These are the pairs omitted if index sharing alone is treated as exhaustive.
- **Exact coordinate:** the decimal coordinate tuple as written in the OBJ, compared without a floating-point tolerance. For computation, coordinates will be parsed as integers scaled by 1,000,000 because the OBJ uses at most six decimal places.
- **Near-duplicate coordinate:** a different coordinate that is merely close. Near duplicates are not coordinate-shared under this plan and must not be merged by an unstated tolerance.
- **Duplicate-coordinate degeneracy:** a face with fewer than three distinct exact coordinates.
- **Geometric zero area:** a face whose exact integer cross product is zero. This includes three distinct collinear coordinates and is counted separately from duplicate-coordinate degeneracy.
- **Contact without a common coordinate:** endpoint-, edge-, or vertex-only geometric contact where no vertex coordinate is shared. That remains a separate unresolved audit item and is not claimed to be covered by this plan.

## Pilot enumeration used to size the work

A preliminary exact-coordinate enumeration was run locally to determine whether the proposed audit is tractable. These pilot numbers were reproduced in v145 by two enumeration routes and are submitted with scripts, pair lists, reconciliation, and execution record for review.

- Vertices: 19,125.
- Unique exact coordinates: 18,489.
- Coordinate-shared pairs: 279,879.
  - Exactly one common coordinate: 223,198.
  - Exactly two common coordinates: 56,681.
  - Three common coordinates: 0.
- Index-shared pairs: 232,343.
- Coordinate-only pairs: 47,536.
  - All 47,536 pilot pairs have exactly one common coordinate.
  - All are non-main/non-main pairs under the existing main/non-main split.
  - Zero-area involvement in the pilot classification: 11,720 pairs with both faces zero-area, 24,096 with exactly one zero-area face, and 11,720 with neither face zero-area.
- No index-shared pair was absent from the coordinate-shared set in the pilot enumeration.

If these pilot counts are reproduced by the audited implementation, the conclusion will be that 232,343 index-shared pairs are not exhaustive under the coordinate-shared definition. That conclusion must wait for the implementation-stage evidence and review.

## Proposed implementation

### 1. Exact parsing

- Parse vertex coordinates directly from their decimal strings into scaled integers.
- Parse faces as 0-based vertex-index triples.
- For each face, retain both its index set and its distinct exact-coordinate set. Retaining the distinct coordinate set is essential for zero-area faces, where two indices may have the same coordinate.
- Do not use floating-point coordinates or a tolerance for identity decisions.

### 2. Coordinate incidence enumeration

- Build a map from each exact coordinate to the sorted set of faces incident to that coordinate.
- For every coordinate, enumerate each unordered pair of incident faces once for that coordinate.
- Count, for each face pair, how many distinct exact coordinates the two faces have in common.
- Sort all output pairs deterministically by `(face1, face2)` with `face1 < face2`.

### 3. Independent reconciliation

Implement a second enumeration route that does not reuse the incidence-map pair counter as its source of truth. The proposed second route is:

- Group vertex indices by exact coordinate.
- For each pair of faces, derive common coordinates from the faces' distinct coordinate sets through a separately written set-intersection pass over candidate pairs generated from coordinate groups.
- Compare the full pair set and common-coordinate counts with the first route.

The two routes must agree exactly. Any disagreement stops the audit as unresolved rather than being averaged or tolerance-adjusted.

### 4. Comparison with index sharing

- Regenerate the index-shared pair set and common-index counts.
- Verify that every index-shared pair is coordinate-shared.
- Produce the coordinate-only difference set.
- Reconcile all counts with explicit equations, including:
  - coordinate-shared = index-shared + coordinate-only;
  - coordinate-shared split by one, two, and three common coordinates;
  - index-shared split by one, two, and three common indices;
  - coordinate-only split by common-coordinate count.

### 5. Classification of coordinate-only pairs

Classify every coordinate-only pair by:

- main/main, main/non-main, or non-main/non-main;
- duplicate-coordinate degeneracy and geometric zero-area status of each face, counted separately as defined above;
- number of common exact coordinates;
- duplicate-coordinate group or groups involved;
- whether the faces' convex hulls intersect only at the shared coordinate point, overlap on a segment, or overlap with area.

The geometric-overlap classification must use exact rational arithmetic based on the scaled-integer coordinates. It must distinguish:

- point-only contact at the shared coordinate;
- segment overlap beyond a point;
- area overlap;
- degenerate segment/triangle and segment/segment cases;
- coplanar and non-coplanar cases.

No floating-point tolerance will be used to decide point, segment, or area overlap. If an exact classification cannot be established for a pair, that pair remains explicitly unresolved.

### 6. Outputs

The implementation stage should submit:

- the audit script or scripts;
- a full coordinate-shared pair CSV with common-coordinate count and index-shared status;
- a coordinate-only pair CSV with the classifications above;
- a summary CSV or table containing every reconciliation count;
- an execution log with working directory, environment, commands, timestamps, exit codes, stdout, and stderr;
- updated README and audit summary;
- SHA-256 values for every submitted file except the checksum file itself.

If the full coordinate-shared CSV is considered too large for submission, the alternative must still include the complete coordinate-only CSV, deterministic regeneration script, pair-set hash, and enough reconciliation data for independent regeneration. That substitution requires explicit review approval; silently omitting the full list is not acceptable.

## Acceptance criteria

The shared-pair exhaustiveness item can be considered passed only if all of the following hold:

1. The OBJ is unchanged.
2. Exact-coordinate parsing is demonstrated, with no tolerance-based merging.
3. Both enumeration routes produce identical pair sets and common-coordinate counts.
4. Index-shared, coordinate-shared, and coordinate-only counts reconcile exactly.
5. Every coordinate-only pair is listed and classified, or explicitly left unresolved with a reason.
6. Point-only, segment-overlap, and area-overlap classifications are exact or explicitly unresolved.
7. A third party can regenerate the outputs from the submitted folder and verify them against the execution record and hashes.
8. Contact without a common coordinate, general coplanar overlap outside this pair set, duplicate-coordinate intent, whole-mesh completeness, and formal adoption remain separate unresolved items unless separately audited.

## Stage gate

Stage 1 enumeration and stage 2 classification are implemented. Remaining review should confirm:

- whether coordinate-shared is the intended geometric definition;
- whether near-duplicate coordinates require a separate tolerance-based audit;
- whether the full 279,879-pair pilot-scale CSV is required in the submission;
- whether exact overlap-dimension classification is required for all coordinate-only pairs in the same stage, or whether enumeration exhaustiveness should be reviewed first.

No shape correction is proposed in this plan. Even if coordinate-only pairs are confirmed, their cause and design intent must be established before any model change is considered.
