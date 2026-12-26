# C1 grey 3D v201 — audit records

## Scope and identity

- `c1-grey-3d-v201.obj` is byte-identical to the v152 OBJ. No vertex, face, or shape change was made for v201; this version records the vertex-link structure of all 418 checked vertices.
- Vertex and face numbers in the CSV files are 0-based.
- The OBJ contains 19,125 vertices and 37,574 faces.
- Main faces are the 22,406 faces whose maximum vertex index is below 11,205. The remaining 15,168 faces are treated as non-main faces in these checks.
- `AUDIT_SUMMARY.md` is the single summary of confirmed results, definitions, limitations, and unresolved items.
- `run.log` records the actual v201 execution described below. It is not carried over from v141 or v152.
- `SHA256SUMS.txt` contains SHA-256 values for the other 301 submitted files. The checksum file itself is excluded by design, so the submitted folder contains 302 files in total.

## Dependencies

- Python 3.
- NumPy for `detail409.py`, `check_cross.py`, `sweep_check.py`, `sat_check.py`, `independent_check.py`, and `aabb.py`.
- The recorded v201 run used Python 3.12.3 and NumPy 1.26.4.
- No network access is required.

## Formal reproduction procedure

Run the following commands once, in this order, from inside this folder. This is the only formal whole-folder reproduction procedure for v201.

1. `python3 detail1007.py`
   - Input: `pairs2343.csv`
   - Output: `detail1007-regenerated.csv`
2. `python3 detail927.py`
   - Input: `pairs2343.csv`
   - Output: `detail927-regenerated.csv`
3. `python3 detail409.py`
   - Inputs: `c1-grey-3d-v201.obj`, `hits409.csv`
   - Output: `hits409-detail.csv`
4. `python3 aggregate409.py`
   - Input: `hits409-detail.csv` produced by step 3
   - Output: `hits409-aggregate-regenerated.csv`
5. `python3 check_cross.py`
   - Input: `c1-grey-3d-v201.obj`
   - Output: `cross-hits.csv`
6. `python3 sweep_check.py`
   - Inputs: `c1-grey-3d-v201.obj`, `cross-hits.csv` produced by step 5
   - Outputs: `sweep-candidates.csv`, `sweep-hits.csv`
7. `python3 sat_check.py`
   - Inputs: `c1-grey-3d-v201.obj`, `sweep-candidates.csv` produced by step 6
   - Output: `sat-hits.csv`
8. `python3 independent_check.py`
   - Inputs: `c1-grey-3d-v201.obj`, `hits409.csv`, `cross-hits.csv`
   - Output: `independent.csv`
9. `python3 aabb.py`
   - Input: `c1-grey-3d-v201.obj`
   - Output: `aabb_candidates.csv`
10. `python3 shared_pairs.py`
    - Input: `c1-grey-3d-v201.obj`
    - Outputs: `shared_pairs.csv`, `shared_pairs.log`
11. `python3 shared_coordinate_audit.py`
    - Input: `c1-grey-3d-v201.obj`
    - Outputs: `coordinate-shared-pairs.csv`, `coordinate-only-pairs.csv`, `shared-coordinate-summary.csv`
12. `python3 shared_coordinate_audit_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `coordinate-shared-pairs.csv`, `coordinate-only-pairs.csv`
    - Output: independent mismatch counts on stdout; exit code 0 only on exact match
13. `python3 coordinate_only_classification.py`
    - Inputs: `c1-grey-3d-v201.obj`, `coordinate-only-pairs.csv`
    - Outputs: `coordinate-only-classification.csv`, `coordinate-only-classification-summary.csv`
14. `python3 coordinate_only_classification_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `coordinate-only-pairs.csv`, `coordinate-only-classification.csv`
    - Output: independent exact-clipping mismatch counts on stdout; exit code 0 only on exact match
15. `python3 all_mesh_candidates.py`
    - Input: `c1-grey-3d-v201.obj`
    - Outputs: `all-mesh-aabb-candidates.csv`, `all-mesh-candidate-summary.csv`
16. `python3 all_mesh_candidates_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `all-mesh-aabb-candidates.csv`, `aabb_candidates.csv`
    - Output: independent y-sweep mismatch counts on stdout; exit code 0 only on exact match
17. `python3 remaining_candidates_classification.py`
    - Inputs: `c1-grey-3d-v201.obj`, `all-mesh-aabb-candidates.csv`
    - Outputs: `remaining-candidates-classification.csv`, `remaining-candidates-classification-summary.csv`
    - Transport note: the submitted classification CSV is split into `remaining-candidates-classification.csv.part-00` and `remaining-candidates-classification.csv.part-01` because the single CSV exceeds the GitHub web upload limit. Concatenating the two parts in order reconstructs `remaining-candidates-classification.csv` byte for byte.
18. `python3 remaining_candidates_classification_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `all-mesh-aabb-candidates.csv`, `remaining-candidates-classification.csv`
    - Output: independent exact-clipping mismatch counts on stdout; exit code 0 only on exact match
19. `python3 segment_overlap_cause.py`
    - Inputs: `c1-grey-3d-v201.obj`, `remaining-candidates-classification.csv` or its two submitted parts
    - Outputs: `segment-overlap-cause.csv`, `segment-overlap-cause-summary.csv`
20. `python3 segment_overlap_cause_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `remaining-candidates-classification.csv` or its two submitted parts, `segment-overlap-cause.csv`
    - Output: independent mismatch counts on stdout; exit code 0 only on exact match
21. `python3 cluster_geometry.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`
    - Outputs: `cluster-geometry.csv`, `cluster-geometry-summary.csv`
22. `python3 cluster_geometry_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`, `cluster-geometry.csv`
    - Output: independent exact-clipping recomputation of intersection endpoints, bounding boxes, and arithmetic-mean centers; mismatch counts on stdout; exit code 0 only on exact match
23. `python3 segment_length_direction.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`
    - Outputs: `segment-length-direction.csv`, `segment-length-direction-summary.csv`
24. `python3 segment_length_direction_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`, `segment-length-direction.csv`, `segment-length-direction-summary.csv`
    - Outputs: `segment-length-direction-summary-independent.csv`; independent exact-clipping per-segment and 41-cluster summary mismatch counts on stdout; exit code 0 only on exact match
    - Definitions: direction is delta/length with sign canonicalized so the first component with absolute value above 1e-12 is positive; cluster direction is the normalized mean of canonical directions; coherence is mean absolute dot product to that direction; parallel means the exact Fraction cross product of the two deltas is (0, 0, 0). Summary statistics use unrounded lengths.

25. `python3 priority409_endpoint.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`
    - Outputs: `priority409-endpoint.csv`, `priority409-endpoint-summary.csv`
    - Definitions: endpoints are sorted lexicographically by exact coordinates; exact barycentric coordinates classify each endpoint on each triangle as face_interior (no zero), edge (one zero), or vertex (two zeros). No tolerance is used.
26. `python3 priority409_endpoint_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`, `priority409-endpoint.csv`, `priority409-endpoint-summary.csv`
    - Output: opposite-direction exact clipping with exact vertex/edge tests; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

27. `python3 priority409_endpoint_exact.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`
    - Outputs: `priority409-endpoint-exact.csv`, `priority409-endpoint-exact-summary.csv`
    - Definitions: exact values are stored as numerator/denominator; edge vertices are global 0-based OBJ vertex indices in cyclic face order; edge_t is the exact parameter from the first edge vertex to the second; vertex is the global 0-based index when applicable.
28. `python3 priority409_endpoint_exact_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `segment-overlap-cause.csv`, `priority409-endpoint-exact.csv`, `priority409-endpoint-exact-summary.csv`
    - Output: opposite-direction exact clipping, signed-area barycentric coordinates, and exact edge identification; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

29. `python3 priority409_connectivity.py`
    - Inputs: `priority409-endpoint-exact.csv`
    - Output: `priority409-connectivity.csv`
    - Definitions: segments are edges between exact rational endpoints; endpoints connect only when all three exact coordinates are equal. Rows cover each priority-409 cluster, all 409 segments, and each component pair.
30. `python3 priority409_connectivity_check.py`
    - Inputs: `priority409-endpoint-exact.csv`, `priority409-connectivity.csv`
    - Output: independent breadth-first-search connectivity recomputation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

31. `python3 priority409_traversal.py`
    - Inputs: `priority409-endpoint-exact.csv`
    - Outputs: `priority409-traversal.csv`, `priority409-traversal-summary.csv`
    - Definitions: cycles start at the lexicographically smallest exact endpoint and first take the smaller neighboring segment ID; the path starts at its lexicographically smaller degree-1 endpoint.
32. `python3 priority409_traversal_check.py`
    - Inputs: `priority409-endpoint-exact.csv`, `priority409-traversal.csv`, `priority409-traversal-summary.csv`
    - Output: independent coverage, continuity, identity, and closure validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

33. `python3 priority409_adjacency.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-endpoint-exact.csv`, `priority409-traversal.csv`
    - Outputs: `priority409-segment-face-correspondence.csv`, `priority409-traversal-adjacency.csv`, `priority409-traversal-adjacency-summary.csv`
    - Definitions: each traversal endpoint is matched to the exact endpoint record; consecutive segment pairs (including cycle closure) record shared faces, vertices, and edges.
34. `python3 priority409_adjacency_check.py`
    - Inputs: the same source records and the three v160 outputs
    - Output: independent correspondence and adjacency validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

35. `python3 priority409_shared_position.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-traversal-adjacency.csv`
    - Outputs: `priority409-shared-position.csv`, `priority409-shared-position-summary.csv`
    - Definitions: exact rational barycentric classification for shared faces, exact collinearity and parameter for shared edges, and exact equality for shared vertices.
36. `python3 priority409_shared_position_check.py`
    - Inputs: the same source records and the two v161 outputs
    - Output: independent signed-area barycentric validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

37. `python3 priority409_edge_distribution.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-shared-position.csv`
    - Outputs: `priority409-edge-distribution.csv`, `priority409-edge-distribution-summary.csv`
    - Definitions: exact rational edge parameters, squared distances from both endpoints, ordering, duplicates, and gaps on each shared edge.
38. `python3 priority409_edge_distribution_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-traversal-adjacency.csv`, and the two v162 outputs
    - Output: independent projection-based validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

39. `python3 priority409_point_edge.py`
    - Inputs: `priority409-shared-position.csv`, `priority409-edge-distribution.csv`
    - Outputs: `priority409-point-edge-correspondence.csv`, `priority409-multi-point-edges.csv`, `priority409-point-edge-summary.csv`
    - Definitions: each adjacency point is reverse-mapped to its hit edges and parameters; multi-point edges list the originating adjacency relation for each point.
40. `python3 priority409_point_edge_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-traversal-adjacency.csv`, and the three v163 outputs
    - Output: independent projection-based validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

41. `python3 priority409_edge_faces.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-point-edge-correspondence.csv`, `priority409-traversal-adjacency.csv`
    - Outputs: `priority409-edge-face-membership.csv`, `priority409-two-edge-points.csv`, `priority409-edge-face-summary.csv`
    - Definitions: every triangle face containing each hit edge is recorded; two-edge points are classified by whether the two edges share a triangle face.
42. `python3 priority409_edge_faces_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, correspondence and adjacency CSVs, and the three v164 outputs
    - Output: independent direct face-scan validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

43. `python3 priority409_face_connections.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-edge-face-membership.csv`, `priority409-two-edge-points.csv`
    - Outputs: `priority409-face-connections.csv`, `priority409-four-point-face-pairs.csv`, `priority409-repeated-faces.csv`, `priority409-face-connection-summary.csv`
    - Definitions: both faces on each hit edge are reconstructed; face pairs are classified as same face, shared edge, shared vertex, or disjoint; repeated faces are tracked.
44. `python3 priority409_face_connections_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, membership CSVs, and the four v165 outputs
    - Output: independent direct face-scan validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

45. `python3 priority409_face_occurrences.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-edge-face-membership.csv`
    - Outputs: `priority409-face-occurrences.csv`, `priority409-face-occurrence-summary.csv`, `priority409-face-occurrence-pairs.csv`, `priority409-face-occurrence-total.csv`
    - Definitions: every face occurrence is listed with adjacency point, edge, and component; occurrence pairs classify same edge, shared edge vertices, and same component.
46. `python3 priority409_face_occurrences_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, membership CSV, and the four v166 outputs
    - Output: independent direct face-scan validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

47. `python3 priority409_face_barycentric.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-face-occurrences.csv`, `priority409-shared-position.csv`
    - Outputs: `priority409-face-barycentric.csv`, `priority409-face-barycentric-pairs.csv`, `priority409-face-barycentric-summary.csv`
    - Definitions: exact rational point coordinates and barycentric coordinates are recorded; classification is face interior, edge, or vertex with no tolerance.
48. `python3 priority409_face_barycentric_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, occurrence and shared-position CSVs, and the three v167 outputs
    - Output: independent signed-area-vector validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

49. `python3 priority409_adjacent_face_edges.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-face-barycentric.csv`
    - Outputs: `priority409-adjacent-face-edges.csv`, `priority409-edge-record-groups.csv`, `priority409-face-edge-pairs.csv`, `priority409-adjacent-face-summary.csv`
    - Definitions: the adjacent face sharing each identified edge, directed edge order, and exact parameters from both faces are recorded.
50. `python3 priority409_adjacent_face_edges_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, barycentric CSV, and the four v168 outputs
    - Output: independent direct face-scan validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

51. `python3 priority409_pair_adjacent_relation.py`
    - Inputs: `c1-grey-3d-v201.obj`, `priority409-face-edge-pairs.csv`, `priority409-adjacent-face-edges.csv`
    - Outputs: `priority409-pair-adjacent-relation.csv`, `priority409-pair-adjacent-summary.csv`
    - Definitions: adjacent faces, shared vertices, and unified exact edge parameters are recorded for all 418 pairs.
52. `python3 priority409_pair_adjacent_relation_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face-edge pairs, barycentric CSV, and the two v169 outputs
    - Output: independent direct face-scan validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

53. `python3 priority409_face_graph.py`
    - Inputs: `priority409-pair-adjacent-relation.csv`
    - Outputs: `priority409-face-graph-connections.csv`, `priority409-face-graph-components.csv`, `priority409-face-graph-degrees.csv`, `priority409-face-graph-summary.csv`
    - Definitions: faces are graph vertices and each original-to-adjacent relation is a separate connection, preserving multiple points and edges.
54. `python3 priority409_face_graph_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, and the four v170 outputs
    - Output: independent breadth-first-search validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

55. `python3 priority409_simple_graph.py`
    - Inputs: `priority409-face-graph-connections.csv`
    - Outputs: `priority409-simple-graph-edges.csv`, `priority409-simple-graph-degrees.csv`, `priority409-simple-graph-components.csv`, `priority409-simple-graph-trace.csv`, `priority409-simple-graph-summary.csv`
    - Definitions: each unordered face pair is one simple edge; all corresponding multigraph connections remain linked.
56. `python3 priority409_simple_graph_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, and the five v171 outputs
    - Output: independent union-find validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

57. `python3 priority409_graph_structure.py`
    - Inputs: `priority409-simple-graph-edges.csv`
    - Outputs: `priority409-graph-structure-components.csv`, `priority409-graph-bridges.csv`, `priority409-graph-articulations.csv`, `priority409-graph-biconnected.csv`, `priority409-graph-edge-classification.csv`, `priority409-graph-structure-summary.csv`
    - Definitions: cycle rank is edges - faces + 1 per component; connection counts remain attached to every classified edge.
58. `python3 priority409_graph_structure_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, and the six v172 outputs
    - Output: independent removal-test and iterative-DFS validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

59. `python3 priority409_block_cut.py`
    - Inputs: biconnected, articulation, bridge, and edge-classification CSVs
    - Outputs: `priority409-block-cut-articulations.csv`, `priority409-block-cut-blocks.csv`, `priority409-block-cut-connections.csv`, `priority409-bridge-contracted-components.csv`, `priority409-bridge-contracted-edges.csv`, `priority409-block-cut-summary.csv`
    - Definitions: block-cut connections join each biconnected block to its articulation faces; contracted components remove all bridges.
60. `python3 priority409_block_cut_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, and the six v174 outputs
    - Output: independent removal-test and iterative-DFS validation; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
61. `python3 priority409_contracted_graph.py`
    - Inputs: bridge-contracted component and edge CSVs from step 59
    - Outputs: `priority409-contracted-graph-nodes.csv`, `priority409-contracted-graph-components.csv`, `priority409-contracted-graph-bridges.csv`, `priority409-contracted-graph-summary.csv`
    - Definitions: contracted nodes keep v174 contracted_index; bridges are contracted graph edges; diameter is the longest shortest path in edges.
62. `python3 priority409_contracted_graph_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, bridge-contracted edge CSV, and the four v175 outputs
    - Output: independent reconstruction from the pair relation and OBJ, with bridges re-determined by DFS lowlink; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
63. `python3 priority409_block_cut_graph.py`
    - Inputs: block-cut block, articulation, and connection CSVs, biconnected CSV, and contracted-graph bridge CSV
    - Outputs: `priority409-block-cut-graph-nodes.csv`, `priority409-block-cut-graph-components.csv`, `priority409-block-cut-bridge-blocks.csv`, `priority409-block-cut-crosscheck.csv`, `priority409-block-cut-graph-summary.csv`
    - Definitions: block nodes are B1-B18 and articulation nodes are A<face>; diameter is the longest shortest path in edges.
64. `python3 priority409_block_cut_graph_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, contracted-graph bridge CSV, and the five v176 outputs
    - Output: independent reconstruction of biconnected components by DFS edge stack and articulations by lowlink; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
65. `python3 priority409_block_internal.py`
    - Inputs: biconnected, articulation, connection, and bridge-block CSVs
    - Outputs: `priority409-block-internal.csv`, `priority409-block-vertex-deletion.csv`, `priority409-block-maximality.csv`, `priority409-block-internal-summary.csv`
    - Definitions: bridge blocks (2 vertices, 1 edge) are recorded separately from biconnected blocks in vertex-deletion tests.
66. `python3 priority409_block_internal_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, and the four v177 outputs
    - Output: independent reconstruction with union-find connectivity checks; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
67. `python3 priority409_block_membership.py`
    - Inputs: biconnected and articulation CSVs
    - Outputs: `priority409-block-vertex-membership.csv`, `priority409-block-pair-sharing.csv`, `priority409-block-edge-membership.csv`, `priority409-block-membership-summary.csv`
68. `python3 priority409_block_membership_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, and the four v178 outputs
    - Output: independent reconstruction of blocks and articulations; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
69. `python3 priority409_obj_face_mapping.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, block membership CSVs
    - Outputs: `priority409-obj-vertex-mapping.csv`, `priority409-obj-edge-mapping.csv`, `priority409-obj-mapping-summary.csv`
70. `python3 priority409_obj_face_mapping_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, pair relation CSV, and the three v179 outputs
    - Output: independent OBJ face parsing and mapping comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
71. `python3 priority409_obj_face_records.py`
    - Inputs: `c1-grey-3d-v201.obj`, vertex mapping CSV, edge mapping CSV
    - Outputs: `priority409-obj-face-records.csv`, `priority409-obj-face-records-summary.csv`
72. `python3 priority409_obj_face_records_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, vertex mapping CSV, edge mapping CSV, and the two v180 outputs
    - Output: independent OBJ face-record parsing and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
73. `python3 priority409_vertex_records.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV
    - Outputs: `priority409-vertex-record-mapping.csv`, `priority409-vertex-record-summary.csv`
74. `python3 priority409_vertex_records_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the two v181 outputs
    - Output: independent vertex-record reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
75. `python3 priority409_vertex_frequency.py`
    - Inputs: vertex-record mapping CSV
    - Outputs: `priority409-vertex-frequency.csv`, `priority409-vertex-duplicate-coords.csv`, `priority409-vertex-frequency-summary.csv`
76. `python3 priority409_vertex_frequency_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the three v182 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
77. `python3 priority409_local_structure.py`
    - Inputs: face records CSV
    - Outputs: `priority409-local-edges.csv`, `priority409-local-structure.csv`, `priority409-local-structure-summary.csv`
78. `python3 priority409_local_structure_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the three v183 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
79. `python3 priority409_local_shape.py`
    - Inputs: face records CSV
    - Outputs: `priority409-local-shape.csv`, `priority409-local-shape-summary.csv`
80. `python3 priority409_local_shape_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the two v184 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
81. `python3 priority409_local_path.py`
    - Inputs: face records CSV
    - Outputs: `priority409-local-path.csv`, `priority409-local-path-summary.csv`
82. `python3 priority409_local_path_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the two v185 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
83. `python3 priority409_face_transitions.py`
    - Inputs: face records CSV, local path CSV
    - Outputs: `priority409-face-transitions.csv`, `priority409-face-transitions-summary.csv`
84. `python3 priority409_face_transitions_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, local path CSV, and the two v186 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
85. `python3 priority409_shared_edge_occurrences.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, face transitions CSV
    - Outputs: `priority409-shared-edge-occurrences.csv`, `priority409-shared-edge-occurrences-summary.csv`
86. `python3 priority409_shared_edge_occurrences_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, face transitions CSV, and the two v187 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
87. `python3 priority409_orientation_consistency.py`
    - Inputs: face records CSV, shared edge occurrences CSV
    - Outputs: `priority409-orientation-faces.csv`, `priority409-orientation-components.csv`, `priority409-orientation-summary.csv`
88. `python3 priority409_orientation_consistency_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, face transitions CSV, and the three v188 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
89. `python3 priority409_boundary_edges.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, orientation faces CSV
    - Outputs: `priority409-boundary-edges.csv`, `priority409-boundary-edges-summary.csv`
90. `python3 priority409_boundary_edges_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, orientation faces CSV, and the two v189 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
91. `python3 priority409_boundary_components.py`
    - Inputs: boundary edges CSV
    - Outputs: `priority409-boundary-components.csv`, `priority409-boundary-edge-components.csv`, `priority409-boundary-components-summary.csv`
92. `python3 priority409_boundary_components_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, and the three v190 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
93. `python3 priority409_boundary_direction.py`
    - Inputs: boundary edges CSV and boundary edge components CSV
    - Outputs: `priority409-boundary-direction-vertices.csv`, `priority409-boundary-direction-order.csv`, `priority409-boundary-direction-components.csv`, `priority409-boundary-direction-summary.csv`
94. `python3 priority409_boundary_direction_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, orientation faces CSV, boundary edge components CSV, and the four v191 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
95. `python3 priority409_boundary_face_components.py`
    - Inputs: boundary edges CSV, boundary edge components CSV, orientation faces CSV
    - Outputs: `priority409-boundary-face-component-edges.csv`, `priority409-boundary-component-face-breakdown.csv`, `priority409-face-component-boundary-breakdown.csv`, `priority409-boundary-face-components-summary.csv`
96. `python3 priority409_boundary_face_components_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, boundary edge components CSV, orientation faces CSV, and the four v192 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
97. `python3 priority409_face_component_boundary_direction.py`
    - Inputs: boundary face component edges CSV, boundary direction order CSV, boundary direction vertices CSV, boundary direction components CSV
    - Outputs: `priority409-face-component-boundary-direction-edges.csv`, `priority409-face-component-boundary-direction-vertices.csv`, `priority409-face-component-boundary-direction-components.csv`, `priority409-face-component-boundary-direction-summary.csv`
98. `python3 priority409_face_component_boundary_direction_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, boundary edge components CSV, orientation faces CSV, boundary edges CSV, and the four v193 outputs
    - Output: independent OBJ reconstruction and comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
99. `python3 priority409_directed_cycle_face_components.py`
    - Inputs: boundary direction order CSV, boundary face component edges CSV, face component boundary direction components CSV
    - Outputs: `priority409-directed-cycle-edges.csv`, `priority409-directed-cycle-vertices.csv`, `priority409-directed-cycles.csv`, `priority409-directed-cycle-summary.csv`
100. `python3 priority409_directed_cycle_face_components_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, boundary edge components CSV, orientation faces CSV, boundary edges CSV, boundary direction order CSV, and the four v194 outputs
    - Output: independent OBJ reconstruction and successor-cycle comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
101. `python3 priority409_cycle_face_membership.py`
    - Inputs: directed cycle edges CSV
    - Outputs: `priority409-cycle-face-edges.csv`, `priority409-cycle-face-membership.csv`, `priority409-checked-face-cycle-membership.csv`, `priority409-face-component-cycle-faces.csv`, `priority409-cycle-face-summary.csv`
102. `python3 priority409_cycle_face_membership_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, shared edge occurrences CSV, boundary edge components CSV, orientation faces CSV, boundary edges CSV, directed cycle edges CSV, and the five v195 outputs
    - Output: independent OBJ reconstruction and cross-tabulation comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
103. `python3 priority409_face_edge_composition.py`
    - Inputs: face records CSV, shared edge occurrences CSV, boundary edges CSV
    - Outputs: `priority409-face-edge-composition-edges.csv`, `priority409-face-edge-composition-faces.csv`, `priority409-face-edge-composition-summary.csv`
104. `python3 priority409_face_edge_composition_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the three v196 outputs
    - Output: independent OBJ reconstruction classified by checked-face occurrence count; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
105. `python3 priority409_vertex_edge_degrees.py`
    - Inputs: boundary edges CSV, shared edge occurrences CSV, face edge composition edges CSV
    - Outputs: `priority409-vertex-edge-degree-edges.csv`, `priority409-vertex-edge-degrees.csv`, `priority409-vertex-edge-degree-summary.csv`
106. `python3 priority409_vertex_edge_degrees_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the three v197 outputs
    - Output: independent OBJ reconstruction and endpoint-counter comparison; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
107. `python3 priority409_vertex_cycle_component.py`
    - Inputs: vertex edge degrees CSV, directed cycle vertices CSV, orientation faces CSV, face records CSV
    - Outputs: `priority409-vertex-cycle-component.csv`, `priority409-vertex-cycle-summary.csv`, `priority409-vertex-component-cross.csv`, `priority409-vertex-cycle-component-summary.csv`
108. `python3 priority409_vertex_cycle_component_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the four v198 outputs
    - Output: independent OBJ reconstruction with union-find boundary cycles and breadth-first face components; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
109. `python3 priority409_component_membership.py`
    - Inputs: orientation faces CSV, face records CSV, boundary edges CSV, shared edge occurrences CSV, vertex cycle component CSV
    - Outputs: `priority409-component-faces.csv`, `priority409-component-vertices.csv`, `priority409-component-edges.csv`, `priority409-component-membership.csv`, `priority409-component-membership-summary.csv`
110. `python3 priority409_component_membership_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the five v199 outputs
    - Output: independent OBJ reconstruction with breadth-first face components and union-find boundary cycles; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
111. `python3 priority409_component_euler.py`
    - Inputs: component faces CSV, component vertices CSV, component edges CSV, component membership CSV
    - Outputs: `priority409-component-euler.csv`, `priority409-component-euler-summary.csv`
112. `python3 priority409_component_euler_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, component membership CSVs, and the two v200 outputs
    - Output: independent OBJ reconstruction with breadth-first face components and union-find boundary cycles; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match
113. `python3 priority409_vertex_link.py`
    - Inputs: face records CSV
    - Outputs: `priority409-vertex-link.csv`, `priority409-vertex-link-summary.csv`
114. `python3 priority409_vertex_link_check.py`
    - Inputs: `c1-grey-3d-v201.obj`, face records CSV, and the two v201 outputs
    - Output: independent OBJ reconstruction with union-find link components; missing/extra/mismatch/duplicate counts on stdout; exit code 0 only on exact match

`shared_pairs.log` is a generated side output and is not one of the 302 submitted files. The other outputs named above are included in the submission.

After reproduction, verify file integrity from inside this folder with:

```sh
sha256sum -c SHA256SUMS.txt
```

That command checks the 301 files listed in `SHA256SUMS.txt`. It does not check `SHA256SUMS.txt` itself.

## Individual checks

Running one script by itself is an individual check, not the formal whole-folder reproduction procedure. In particular:

- `aggregate409.py` depends on the current `hits409-detail.csv`.
- `sweep_check.py` compares against the current `cross-hits.csv`.
- `sat_check.py` depends on the current `sweep-candidates.csv`.
- `independent_check.py` depends on the current `hits409.csv` and `cross-hits.csv`.

For a whole-folder result, use the one-hundred-fourteen-step order above rather than combining separate partial runs.

## Definitions used in the summary

- 439,802 is the number of main/non-main candidate pairs produced by the spatial-grid candidate extraction in `check_cross.py`.
- 9,433 is the number of main/non-main candidate pairs whose axis-aligned bounding boxes overlap, as produced by the sweep/AABB candidate extraction. These are different candidate sets from different extraction methods; neither number is itself an intersection count.
- The 409 priority pairs produce 815 detailed detection records in `hits409-detail.csv`: 808 normal records and 7 boundary-classified records.
- Aggregating those 815 records by unique face pair gives 409 pairs: 404 pairs containing normal records and 5 boundary-only pairs.
- Boundary classification uses `min_bary < 1e-8`; it is a numerical classification, not proof of exact geometric boundary contact.
- Coordinate-shared means at least one exact vertex coordinate is common, regardless of vertex index. Coordinate-only means coordinate-shared with no common vertex index. Coordinates are compared as integers scaled by 1,000,000, with no tolerance.
- Duplicate-coordinate degeneracy means fewer than three distinct exact coordinates. Geometric zero area means the exact integer cross product is zero, including three distinct collinear coordinates. These are counted separately.
- Coplanar-or-collinear is exact plane/line membership, not parallelism alone. Triangle/triangle requires parallel normals and a vertex in the other plane; segment/triangle requires direction parallel to the plane and an endpoint in the plane; segment/segment requires parallel directions and a point on the other segment's line.
- Intersection-dimension classification of all 335,765 AABB candidates is complete. The cause and design intent of classified contacts are separate unresolved items.

## Limitations and unresolved items

The following remain unresolved and must not be treated as passed:

- Cause and design intent of segment-overlap intersections beyond ordinary shared-edge adjacency, including the 409-pair set, and whether the 656 degenerate faces are intended.
- Cause and design intent of coplanar, endpoint, edge, and vertex contacts whose existence and intersection dimension have been classified.
- Design intent of duplicate coordinates and the 656 zero-area faces.
- Cause and design intent of the 409 priority pairs.
- A fully independent triangle-intersection verification. Cross and Sweep use different candidate extraction but related segment/triangle logic, and SAT receives Sweep's 9,433 candidates.
- Formal adoption of the model.

Reproducing the 114 commands verifies these records and outputs; it does not by itself prove that the unresolved geometry is safe or complete.
