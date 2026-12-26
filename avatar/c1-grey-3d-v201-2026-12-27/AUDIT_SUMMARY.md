# Audit summary v201

## Submission identity

- `c1-grey-3d-v201.obj` is byte-identical to the v152 OBJ.
- V153 measures every non-ordinary intersection segment length and canonical direction, independently verified by exact convex clipping. It does not change vertices, faces, or shape.
- The folder contains 302 submitted files. `SHA256SUMS.txt` lists SHA-256 values for the other 301 files and excludes itself by design.
- `run.log` is the actual v201 execution record for the one-hundred-fourteen-step procedure in `README.md`; it is not a v141 or v152 log carried forward.
- Face and vertex numbers are 0-based. The OBJ has 19,125 vertices and 37,574 faces: 22,406 main faces and 15,168 non-main faces under the maximum-vertex-index split documented in `README.md`.

## Confirmed scoped results

- Duplicate-coordinate degenerate faces: 656, defined by fewer than three distinct exact coordinates.
- Geometric zero-area faces: 656, defined by an exact zero integer cross product. Geometric zero-area faces without duplicate coordinates: 0, so there are no additional three-distinct-coordinate collinear faces in this OBJ. Design intent remains unconfirmed.
- Duplicate-coordinate groups: 20.
- Main non-shared intersections found in the scoped check: 9.
- Main shared-one-vertex opposite-edge interior hits: 8.
- Non-main shared-one-vertex hits: 44, classified as 42 duplicate-coordinate-edge cases and 2 boundary-segment cases, with 0 interior cases in that scoped classification.
- Non-main non-shared hits: 2,343, partitioned into:
  - 1,007 pairs involving a zero-area face;
  - 927 normal-face pairs with exactly one common coordinate;
  - 409 normal-face pairs with no common coordinate.
- The 1,007, 927, and 409 classes are pairwise disjoint and together account for all 2,343 pairs in that scoped list.
- Regenerated 1,007 and 927 pair lists match their classified lists.
- Shared-index face pairs: 232,343 total, consisting of 176,318 pairs sharing one vertex index and 56,025 pairs sharing two vertex indices. No pair shares three vertex indices, and no main/non-main pair shares a vertex index.
- All-face AABB-overlap candidates: 335,765 under the AABB extraction definition.

## The 815 records and 409 pairs

These numbers describe different aggregation levels and are not contradictory:

- `hits409-detail.csv` contains 815 detailed detection records for the 409 priority face pairs.
- Of those records, 808 are normal records and 7 are boundary-classified records, so 808 + 7 = 815.
- Aggregating the records by unique face pair gives 409 pairs.
- Of those pairs, 404 contain normal records and 5 are boundary-only pairs, so 404 + 5 = 409.
- Boundary classification uses `min_bary < 1e-8`. It is numerical and does not prove exact geometric boundary contact.

## Main/non-main candidate and hit counts

- 439,802 is the spatial-grid candidate count from `check_cross.py`.
- 9,433 is the AABB-overlap candidate count used by the sweep/SAT route.
- These candidate counts come from different extraction methods and must not be read as the same kind of candidate count.
- Cross, Sweep, and SAT each report the same 1,031 main/non-main hit pairs, and their hit CSV files agree.
- This agreement has an independence limitation: Cross and Sweep extract candidates differently but use related segment/triangle intersection logic, while SAT receives Sweep's 9,433 candidate pairs. The result is therefore not three fully independent geometric verifications and not a complete whole-mesh audit.

## Reproduction

Use only the one-hundred-fourteen-step formal procedure in `README.md`, in the order recorded in `run.log`:

`detail1007.py` → `detail927.py` → `detail409.py` → `aggregate409.py` → `check_cross.py` → `sweep_check.py` → `sat_check.py` → `independent_check.py` → `aabb.py` → `shared_pairs.py` → `shared_coordinate_audit.py` → `shared_coordinate_audit_check.py` → `coordinate_only_classification.py` → `coordinate_only_classification_check.py` → `all_mesh_candidates.py` → `all_mesh_candidates_check.py` → `remaining_candidates_classification.py` → `remaining_candidates_classification_check.py` → `segment_overlap_cause.py` → `segment_overlap_cause_check.py` → `cluster_geometry.py` → `cluster_geometry_check.py` → `segment_length_direction.py` → `segment_length_direction_check.py` → `priority409_endpoint.py` → `priority409_endpoint_check.py` → `priority409_endpoint_exact.py` → `priority409_endpoint_exact_check.py` → `priority409_connectivity.py` → `priority409_connectivity_check.py` → `priority409_traversal.py` → `priority409_traversal_check.py` → `priority409_adjacency.py` → `priority409_adjacency_check.py` → `priority409_shared_position.py` → `priority409_shared_position_check.py` → `priority409_edge_distribution.py` → `priority409_edge_distribution_check.py` → `priority409_point_edge.py` → `priority409_point_edge_check.py` → `priority409_edge_faces.py` → `priority409_edge_faces_check.py` → `priority409_face_connections.py` → `priority409_face_connections_check.py` → `priority409_face_occurrences.py` → `priority409_face_occurrences_check.py` → `priority409_face_barycentric.py` → `priority409_face_barycentric_check.py` → `priority409_adjacent_face_edges.py` → `priority409_adjacent_face_edges_check.py` → `priority409_pair_adjacent_relation.py` → `priority409_pair_adjacent_relation_check.py` → `priority409_face_graph.py` → `priority409_face_graph_check.py` → `priority409_simple_graph.py` → `priority409_simple_graph_check.py` → `priority409_graph_structure.py` → `priority409_graph_structure_check.py` → `priority409_block_cut.py` → `priority409_block_cut_check.py`

Individual script runs are partial checks and do not replace that whole-folder procedure.

## Shared-pair stage 1 enumeration

- Exact coordinates were parsed as integers scaled by 1,000,000, with no tolerance or near-coordinate merging.
- Unique exact coordinates: 18,489.
- Coordinate-shared pairs: 279,879, consisting of 223,198 pairs with one common coordinate, 56,681 with two common coordinates, and 0 with three common coordinates.
- Index-shared pairs: 232,343, consisting of 176,318 pairs with one common index, 56,025 with two common indices, and 0 with three common indices.
- Coordinate-only pairs: 47,536, all with exactly one common coordinate and no common vertex index.
- Reconciliation: 232,343 + 47,536 = 279,879. Index-shared pairs absent from the coordinate-shared set: 0.
- Route A (`shared_coordinate_audit.py`) and independent route B (`shared_coordinate_audit_check.py`) agree exactly: missing 0, extra 0, value mismatches 0, duplicate rows 0 for both the full coordinate-shared list and the coordinate-only list.
- Therefore, under the exact coordinate-shared definition, the 232,343 index-shared pairs are not exhaustive; 47,536 coordinate-only pairs must be included.
- Stage 1 establishes enumeration only; stage 2 classification is reported separately below.

## Shared-pair stage 2 geometric classification

- All 47,536 coordinate-only pairs were classified by exact convex-hull intersection dimension.
- Point-only contact: 47,536.
- Segment overlap: 0.
- Area overlap: 0.
- Unresolved: 0.
- Hull pairs: segment/segment 11,720; segment/triangle 12,048; triangle/segment 12,048; triangle/triangle 11,720.
- All 47,536 pairs are non-main/non-main.
- Coplanar-or-collinear pairs under the definitions in `README.md`: 0; not coplanar-or-collinear: 47,536.
- Route A candidate-vertex classification and independent route B exact convex clipping agree exactly: missing 0, extra 0, mismatches 0, duplicate rows 0.
- This result means these coordinate-only pairs touch only at their shared coordinate point. It does not establish whole-mesh safety, contact exhaustiveness without a common coordinate, duplicate-coordinate intent, or formal adoption.

## Stage 3A all-mesh AABB candidates

- Exact scaled-integer x-sweep route A and independent y-sweep route B both generated 335,765 closed-AABB-overlap candidate pairs.
- Independent comparison: missing 0, extra 0, field mismatches 0, duplicate rows 0. The pre-existing `aabb_candidates.csv` also matches the exact candidate set, regions, and shared-index counts with missing 0, extra 0, mismatches 0, and duplicate rows 0.
- Candidate regions: main/main 174,043; main/non-main 9,433; non-main/non-main 152,289.
- Prior-status partition: index-shared but not fully geometrically classified 232,343; coordinate-only and classified point-only in stage 2: 47,536; no common coordinate and not yet geometrically classified: 55,886.
- No-common-coordinate candidates by region: main/main 30,020; main/non-main 9,433; non-main/non-main 16,433.
- Any intersecting or touching face hulls must have overlapping closed AABBs, so pairs outside this candidate set cannot intersect or touch. Candidate generation is therefore exhaustive for intersection/contact, but geometric classification inside the candidate set is not yet complete.

## Stage 3B remaining-candidate geometric classification

- Target: 288,229 candidates, consisting of 232,343 index-shared pairs and 55,886 pairs with no common coordinate. The 47,536 coordinate-only point-contact pairs from stage 2 are excluded from reclassification but remain part of the 335,765-candidate correspondence.
- Exact classification: no intersection 54,425; point-only contact 175,664; segment overlap 58,140; area overlap 0; unresolved 0.
- Index-shared pairs: point-only 175,652; segment overlap 56,691; no intersection 0; area overlap 0.
- No-common-coordinate pairs: no intersection 54,425; point-only 12; segment overlap 1,449; area overlap 0.
- Combined with stage 2, all 335,765 AABB candidates classify as no intersection 54,425; point-only 223,200; segment overlap 58,140; area overlap 0; unresolved 0.
- Route A candidate-vertex classification and independent route B exact convex clipping agree exactly: missing 0, extra 0, mismatches 0, duplicate rows 0.
- Degenerate-face involvement in the stage 3B target: 4,256 pairs. Coplanar-or-collinear pairs under the corrected exact definitions in `README.md`: 5,803. The corrected definition requires actual plane/line membership, not parallelism alone; the count is unchanged after re-aggregation.
- Segment overlap includes ordinary shared-edge adjacency. This classification does not by itself establish the cause or design intent of non-adjacent segment intersections, whether degenerate faces are intended, whole-model safety, or formal adoption.

- Transport note: `remaining-candidates-classification.csv` is submitted as two ordered parts, `remaining-candidates-classification.csv.part-00` and `remaining-candidates-classification.csv.part-01`, because the single CSV exceeds the GitHub web upload limit. Concatenation reconstructs the CSV byte for byte.

## Segment-overlap cause classification

- Segment-overlap pairs: 58,140.
- Ordinary shared-edge adjacency, defined by two common vertex indices: 56,025.
- Non-ordinary segment overlaps: 2,115, forming 41 connected clusters in the face-pair graph.
- Non-ordinary categories: shared one index with two common coordinates 656; shared one index with one common coordinate 10; no common coordinate 1,449; other 0.
- No-common-coordinate segment overlaps by region: main/non-main 1,031; non-main/non-main 409; main/main 9.
- All 2,115 non-ordinary pairs are triangle/triangle, involve no duplicate-coordinate-degenerate face, and are not coplanar-or-collinear under the corrected exact definition.
- Largest non-ordinary clusters: 382 pairs involving leg_a/main and foot_a/leg_a; 376 pairs involving leg_b/main and foot_b/leg_b; 164 pairs involving face/main and face/face; 128 hand_a/main; 125 hand_b/main; 118 face/main; 58 foot_a/main; 58 foot_b/main. Remaining clusters are listed in `segment-overlap-cause-summary.csv`.
- Independent cause-classification check: missing 0, extra 0, mismatches 0, duplicate rows 0.
- This separates ordinary adjacency from other segment overlaps and attributes the others by component and cluster. It does not by itself prove design intent or authorize shape changes.

## Non-ordinary cluster geometry

- All 41 clusters are summarized in `cluster-geometry.csv` with pair/face counts, categories, component pairs, exact intersection-point bounding boxes, and centers.
- Clusters 1 and 2 are the leg/foot/main intersection regions: 382 pairs centered near (-0.227, 0.202, 0.057) and 376 pairs centered near (0.219, 0.202, 0.053).
- Clusters 3 and 6 are face/main regions near y=1.40-1.42 and z=0.42-0.43, with 164 and 118 pairs.
- Clusters 4 and 5 are hand/main regions near x=-0.625 and x=0.622, y=0.640, with 128 and 125 pairs.
- Clusters 7 and 8 are foot/main regions near x=-0.150 and x=0.150, y=0.183, with 58 pairs each.
- Clusters 9-29 are predominantly shared1-two-coordinate pole/ring regions in hands, feet, legs, and face.
- Clusters 30-32 are small main/main regions with 10, 4, and 3 pairs.
- Clusters 33-41 are small face/main or face/face regions near the face center.
- Priority 409 pairs consist of foot/leg intersections 364 and face/face intersections 45.
- Independent exact-clipping recomputation matches all 41 cluster bounding boxes and arithmetic-mean centers at the submitted six-decimal precision: missing 0, extra 0, mismatches 0, duplicate rows 0.
- Every non-ordinary pair has exactly two intersection endpoints under the independent clipping route.
- Center means arithmetic mean of the two intersection endpoints from every pair in the cluster, not the bounding-box center.
- Spatial attribution does not by itself prove whether component embedding or pole structure is intended design. No shape change is authorized by this classification.

## Segment length and direction

- All 2,115 non-ordinary intersection segments are listed in `segment-length-direction.csv` with exact squared length, length, and sign-canonical unit direction.
- Overall length minimum is about 0.000006, maximum about 0.116455, mean about 0.013181, and median about 0.005001.
- Cluster summaries in `segment-length-direction-summary.csv` include length range/mean/median, mean absolute dot product to the cluster mean direction, and exact parallel segment-pair counts.
- Priority 409 segments are split into foot/leg 364 and face/face 45 in the execution record.
- Independent exact-clipping recomputation matches all submitted lengths and directions: missing 0, extra 0, mismatches 0, duplicate rows 0.
- v154 independently recomputed all 41 cluster summary rows from unrounded exact-clipping lengths/directions in `segment-length-direction-summary-independent.csv`, including length min/max/mean/median, mean absolute dot product to the normalized cluster mean direction, and exact parallel-pair counts. Direction sign is canonicalized by the first component with absolute value above 1e-12 being positive; parallel means exact Fraction cross product (0, 0, 0).
- Length and direction features do not by themselves prove design intent.

## Unresolved items

The following remain unresolved and are not passed:

- Cause and design intent of non-adjacent segment intersections, including the 409-pair set.
- Cause and design intent of coplanar, endpoint, edge, and vertex contacts whose existence and intersection dimension have been classified.
- Duplicate-coordinate and zero-area-face design intent.
- Cause, body-part attribution, and design intent of the 409 priority pairs.
- Fully independent triangle-intersection verification.
- Formal adoption of the model.
- v155 exactly classifies both intersection endpoints of all 409 priority pairs (foot/leg 364, face/face 45) on each triangle in `priority409-endpoint.csv`, with pattern counts in `priority409-endpoint-summary.csv`. Route A uses exact barycentric coordinates; the independent route B clips in the opposite direction and uses exact vertex/edge tests. Missing 0, extra 0, mismatches 0, duplicates 0 for both individual and summary rows. No endpoint is a vertex. Five face/face pairs have edge/edge at both endpoints; every other endpoint is edge on one triangle and face_interior on the other. Cause, design intent, and repair direction remain unconfirmed.
- v156 stores exact rational coordinates for both endpoints of all 409 priority pairs in `priority409-endpoint-exact.csv`, together with exact barycentric coordinates on both triangles, identified edge vertex indices and exact edge parameters where on an edge, and vertex indices where applicable. Independent route B uses opposite-direction clipping and signed-area barycentric coordinates. Missing 0, extra 0, mismatches 0, duplicates 0 for individual and summary rows. Cause, design intent, and repair direction remain unconfirmed.
- v157 corrects only submission-record counts and run.log command numbering: 76 submitted files, 75 SHA256SUMS targets, and [1/28] through [28/28]. The 28 commands, order, outputs, OBJ, and endpoint data are unchanged from v156. Cause, design intent, and repair direction remain unconfirmed.
- v158 audits exact endpoint connectivity of the priority 409 segments in `priority409-connectivity.csv`, by cluster, overall, and component pair. Endpoints connect only on exact rational coordinate equality. Independent breadth-first search agrees: missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v159 restores traversal order for all five priority-409 components in `priority409-traversal.csv`: four cycles returning to their start and one five-segment path between degree-1 endpoints. Independent validation confirms coverage, exact continuity, segment identity, and closure with missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v160 records, for all 409 priority segments, endpoint face/edge correspondence from the exact classification, and for every consecutive traversal pair including cycle closure, shared faces, vertices, and edges. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v161 classifies all 408 adjacency points exactly against shared faces, edges, and vertices, recording rational barycentric coordinates, edge parameters, and vertex hits. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v162 records distribution of the 408 adjacency points along shared edges: 412 edge hits on 410 unique edges, exact parameters, endpoint distances, ordering, duplicates, and gaps. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v163 reverse-maps all 408 adjacency points to 412 edge hits and identifies the originating adjacency relation for each point on the two multi-point edges. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v164 records every triangle face containing each hit edge for all 408 adjacency points and classifies the four two-edge points by shared triangle-face membership. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v165 reconstructs both faces on each of the 412 hit edges, classifies face-pair connections for all 408 points, details the four two-edge points, and tracks repeated faces. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v166 lists every occurrence of the 412 faces around hit edges with adjacency point, edge, and component, and classifies occurrence pairs. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v167 records exact rational coordinates and barycentric coordinates for all 824 face occurrences and classifies face interior, edge, or vertex without tolerance. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v168 records adjacent faces, directed edge order, and exact edge parameters from both sides for all 824 occurrences. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v169 records adjacent-face relations, shared vertices, and unified exact edge parameters for all 418 pairs. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v170 records the face connection graph, components, and degree distribution for all 418 pairs, separating same-adjacent cases. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v171 maps 836 multigraph connections to 410 simple face-pair edges and records degrees, components, and trace records. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v172 records cycle rank, bridges, articulation points, and biconnected components for the 410-edge simple graph. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v173 records the block-cut graph and bridge-contracted components. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v174 corrects original-component numbers for all 20 bridge-contracted components, including five singleton faces. Independent validation reports missing 0, extra 0, mismatches 0, duplicates 0.
- v175 records the bridge-contracted graph: 20 nodes, 10 bridge edges, 10 contracted-graph components, all 10 components trees, maximum degree 2, maximum diameter 4. Independent reconstruction from the v169 pair relation and OBJ, with bridges re-determined by DFS lowlink, reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v176 records the block-cut graph: 18 block nodes, 8 articulation nodes, 16 connection edges, 10 components, all 10 components trees, maximum degree 2, maximum diameter 6. All 10 bridges correspond uniquely to 10 blocks, and original-component numbers match the v175 contracted graph for all 10 bridges. Independent reconstruction of biconnected components by DFS edge stack reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v177 records block-internal connectivity for 18 blocks, 420 single-vertex deletion tests with 0 disconnected results among biconnected blocks, 10 bridge blocks recorded separately, and 8 adjacent-block maximality pairs with 0 combinable pairs. Independent reconstruction with union-find connectivity reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v178 records block membership: 412 vertices, 404 in one block, 8 articulations in two blocks, 0 in three or more, 153 block pairs with 0 pairs sharing a non-articulation vertex, and 410 edges each in exactly one block with endpoints contained. Independent reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v179 records direct OBJ face mapping: 37,574 OBJ faces, 412 graph vertices all within OBJ range and present in v169, 0 out of range, 0 missing, 0 duplicates, and 410 edges with 0 endpoints out of range. Independent OBJ parsing reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v180 records OBJ face-record consistency for 412 faces: all have three vertex indices, syntax errors 0, indices out of the 1-19,125 range 0, duplicate indices within a face 0, and 410 edge endpoints all within the checked face set. Independent parsing reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v181 records vertex-record mapping for 412 faces: 1,236 vertex references, 418 unique referenced vertices, bad records 0, with original coordinate strings and exact integer scaled coordinates. Independent reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v182 records reference frequency and coordinate identity for 418 unique vertices: 1,236 references, frequency distribution 1:6, 2:94, 3:240, 4:70, 5:6, 6:2, coordinate variants 0, duplicate-coordinate groups among distinct indices 0. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v183 records local connection structure for 418 unique vertices: 826 local edges (416 in one checked face, 410 in two), edges outside target 0, link kinds closed 2 and open 416, separated 0. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v184 records local graph degrees and shape classification for 418 unique vertices: closed 2 (endpoints 0, branch 0), open 416 (endpoints 2, branch 0), separated 0, vertices with multi-edges 0, maximum degree 2. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v185 records local graph path and cycle order for 418 unique vertices: closed 2, open 416, duplicate vertices 0, duplicate edges 0, not covering 0, closed start equals end 2. Path edges are cross-referenced to generating face numbers. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v186 records face-sequence adjacency and transitions for 418 unique vertices: transitions 820, closing transitions 2, shared edge missing 0, repeated face pairs 410. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v187 records shared-edge face occurrence counts and directions: unique shared edges 410, checked-face count 2 for all 410, whole-OBJ count 2 for all 410, direction relation opposite for all 410. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v188 records whole-graph face orientation consistency: 412 faces, 410 shared edges, 10 components, propagated faces 412, conflicts 0, parity distribution 0:412, result consistent. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v189 records boundary edge extraction and directions: boundary occurrences 416, unique boundary edges 416, checked-face count 1 for all 416, whole-OBJ count 2 for all 416, boundary vertices 416, vertex degree 2 for all 416. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v190 records boundary edge graph connected components: boundary edges 416, boundary vertices 416, components 16, component edge counts 33;33;33;33;57;59;57;57;6;6;10;4;10;4;7;7, degree 2 for all 416 vertices. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v191 records boundary edge direction continuity: boundary edges 416, boundary vertices 416, components 16, in-degree 1 and out-degree 1 for all 416 vertices, all 16 component sequences closed, unordered edges 0. Original face vertex order and propagated directed edges are recorded separately. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v192 records boundary component to face component correspondence: boundary edges 416, boundary vertices 416, boundary components 16, face components 10, boundary components spanning multiple face components 0, face components with multiple boundary components 6. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v193 reaggregates propagated boundary direction by face-graph component: boundary edges 416, boundary vertices 416, boundary components 16, face components 10, directed cycles 16. Every face-component vertex row has in-degree 1 and out-degree 1. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v194 reconstructs the directed boundary cycles cycle by cycle: boundary edges 416, boundary vertices 416, directed cycles 16, boundary components 16, face components 10. Every cycle is closed, belongs to one boundary component and one face component, and the 416 edges and 416 vertices are covered exactly once. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v195 aggregates checked-face membership for the directed cycles: boundary edges 416, directed cycles 16, checked faces with boundary edges 410, faces in multiple cycles 0, face components 10. Six checked faces carry two boundary edges each and 404 carry one. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v196 classifies all three edges of the 412 checked faces: edge occurrences 1,236, boundary occurrences 416, shared occurrences 820; faces with 0/1/2/3 boundary edges are 2/404/6/0. Independent OBJ reconstruction by occurrence count reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v197 aggregates edge degrees by vertex: boundary edges 416, shared edges 410, vertices 418; boundary degree sum 832, shared degree sum 820, total degree sum 1,652. Boundary degree distribution is 0:2 and 2:416; shared degree distribution is 0:6, 1:94, 2:240, 3:70, 4:6, 6:2. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v198 maps all 418 checked vertices to boundary cycles and face-graph components: 416 vertices belong to 16 boundary cycles, 2 boundary-degree-zero vertices belong to no cycle, and all 418 belong to exactly one of 10 face components. Cycle vertex counts are 33;33;33;33;57;59;57;57;6;6;10;4;10;4;7;7; face-component vertex counts are 66;66;116;114;7;7;14;14;7;7. Independent OBJ reconstruction with union-find boundary cycles and breadth-first face components reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v199 records face, vertex, and edge membership for the 10 face-graph components: faces 412, vertices 418, boundary edges 416, shared edges 410, total edges 826, boundary cycles 16. Component face counts are 66;66;116;114;6;6;14;14;5;5; vertex counts 66;66;116;114;7;7;14;14;7;7; boundary-edge counts 66;66;116;114;6;6;14;14;7;7; shared-edge counts 66;66;116;114;6;6;14;14;4;4. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. Cause, design intent, and repair direction remain unconfirmed.
- v200 records the Euler characteristic of the 10 face-graph components: component values are 0;0;0;0;1;1;0;0;1;1, total 4, with boundary-cycle counts 2;2;2;2;1;1;2;2;1;1, total 16. Face, vertex, and edge membership records are 412, 418, and 826, with duplicate membership 0 in each category. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. This does not establish surface type, hole meaning, design intent, or repair direction.
- v201 records vertex-link structure for all 418 checked vertices: incident-face records 1,236, link-vertex records 1,652, link-edge records 1,236. Link kinds are closed 2 and open 416; shapes are closed with endpoints 0, branches 0, isolated vertices 0, components 1 for 2 vertices, and open with endpoints 2, branches 0, isolated vertices 0, components 1 for 416 vertices. Total endpoints 832, internal link vertices 820, branch link vertices 0, isolated link vertices 0. Independent OBJ reconstruction reports missing 0, extra 0, mismatches 0, duplicates 0. This does not establish geometric safety, cause, design intent, or repair direction.
