#!/usr/bin/env python3
"""Record face correspondence and adjacency along priority-409 traversal."""

import csv
from collections import Counter, defaultdict
from itertools import combinations


def load_faces():
    faces = []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1 for part in line.split()[1:4]))
    return faces


def edge_set(face):
    return {tuple(sorted(pair)) for pair in combinations(face, 2)}


def main():
    faces = load_faces()
    exact = {}
    with open("priority409-endpoint-exact.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            exact[f"{row['face1']}-{row['face2']}"] = row
    traversal = []
    with open("priority409-traversal.csv", newline="", encoding="utf-8") as handle:
        traversal = list(csv.DictReader(handle))
    correspondence = []
    for row in traversal:
        source = exact[row["segment_id"]]
        # Match traversal endpoints to exact endpoint1/2 by coordinates.
        ends = []
        for prefix in ("from", "to"):
            point = tuple(row[f"{prefix}_{axis}"] for axis in "xyz")
            for index in (1, 2):
                if point == tuple(source[f"endpoint{index}_{axis}"] for axis in "xyz"):
                    ends.append(index)
        assert len(ends) == 2 and ends[0] != ends[1]
        record = {key: row[key] for key in
                  ("component_index", "order", "segment_id", "face1", "face2",
                   "cluster_id", "component_pair")}
        for label, index in zip(("from", "to"), ends):
            for side in (1, 2):
                record[f"{label}_face{side}_class"] = source[f"endpoint{index}_face{side}_class"]
                record[f"{label}_face{side}_edge_vertices"] = \
                    source[f"endpoint{index}_face{side}_edge_vertices"]
                record[f"{label}_face{side}_edge_t"] = source[f"endpoint{index}_face{side}_edge_t"]
        correspondence.append(record)
    with open("priority409-segment-face-correspondence.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(correspondence[0]))
        writer.writeheader(); writer.writerows(correspondence)

    by_component = defaultdict(list)
    for row in traversal:
        by_component[int(row["component_index"])].append(row)
    adjacency, summary = [], []
    for component_index, rows in sorted(by_component.items()):
        rows.sort(key=lambda row: int(row["order"]))
        is_cycle = tuple(rows[0][f"from_{axis}"] for axis in "xyz") == \
            tuple(rows[-1][f"to_{axis}"] for axis in "xyz")
        pairs = list(zip(rows, rows[1:]))
        if is_cycle:
            pairs.append((rows[-1], rows[0]))
        relation_counts = Counter()
        for current, following in pairs:
            faces_a = {int(current["face1"]), int(current["face2"])}
            faces_b = {int(following["face1"]), int(following["face2"])}
            shared_faces = sorted(faces_a & faces_b)
            vertices_a = set()
            vertices_b = set()
            for face in faces_a:
                vertices_a.update(faces[face])
            for face in faces_b:
                vertices_b.update(faces[face])
            shared_vertices = sorted(vertices_a & vertices_b)
            edges_a, edges_b = set(), set()
            for face in faces_a:
                edges_a.update(edge_set(faces[face]))
            for face in faces_b:
                edges_b.update(edge_set(faces[face]))
            shared_edges = sorted(edges_a & edges_b)
            relation = (f"shared_faces_{len(shared_faces)}"
                        f"_shared_vertices_{len(shared_vertices)}"
                        f"_shared_edges_{len(shared_edges)}")
            relation_counts[relation] += 1
            adjacency.append({
                "component_index": component_index,
                "from_order": current["order"], "to_order": following["order"],
                "from_segment_id": current["segment_id"],
                "to_segment_id": following["segment_id"],
                "shared_endpoint_x": current["to_x"],
                "shared_endpoint_y": current["to_y"],
                "shared_endpoint_z": current["to_z"],
                "shared_faces": ";".join(map(str, shared_faces)),
                "shared_vertices": ";".join(map(str, shared_vertices)),
                "shared_edges": ";".join(f"{a}-{b}" for a, b in shared_edges),
                "relation": relation,
            })
        summary.append({
            "component_index": component_index,
            "component_pair": rows[0]["component_pair"],
            "segments": len(rows), "adjacencies": len(pairs),
            "is_cycle": str(is_cycle).lower(),
            "relations": ";".join(f"{key}:{relation_counts[key]}"
                                  for key in sorted(relation_counts)),
        })
    with open("priority409-traversal-adjacency.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(adjacency[0]))
        writer.writeheader(); writer.writerows(adjacency)
    with open("priority409-traversal-adjacency-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("correspondence_rows", len(correspondence))
    print("adjacency_rows", len(adjacency))
    for row in summary:
        print(row["component_index"], row["component_pair"], row["segments"],
              row["adjacencies"], row["is_cycle"], row["relations"])


if __name__ == "__main__":
    main()
