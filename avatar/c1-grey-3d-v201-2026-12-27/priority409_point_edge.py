#!/usr/bin/env python3
"""Point-to-edge reverse correspondence for 408 adjacency points."""

import csv
from collections import Counter, defaultdict
from itertools import combinations


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    positions = read_csv("priority409-shared-position.csv")
    distribution = read_csv("priority409-edge-distribution.csv")
    by_point = defaultdict(list)
    for row in distribution:
        key = (row["component_index"], row["from_order"], row["to_order"],
               row["from_segment_id"], row["to_segment_id"])
        by_point[key].append(row)
    point_rows = []
    for row in positions:
        key = (row["component_index"], row["from_order"], row["to_order"],
               row["from_segment_id"], row["to_segment_id"])
        hits = sorted(by_point[key], key=lambda hit: hit["edge"])
        edges = [tuple(map(int, hit["edge"].split("-"))) for hit in hits]
        shared_vertices = set()
        for first, second in combinations(edges, 2):
            shared_vertices.update(set(first) & set(second))
        point_rows.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"],
            "point_x": row["shared_endpoint_x"],
            "point_y": row["shared_endpoint_y"],
            "point_z": row["shared_endpoint_z"],
            "edge_hit_count": len(hits),
            "edges": ";".join(hit["edge"] for hit in hits),
            "edge_parameters": ";".join(
                f"{hit['edge']}:{hit['parameter']}" for hit in hits),
            "shared_vertices_among_hit_edges": ";".join(
                map(str, sorted(shared_vertices))),
        })
    with open("priority409-point-edge-correspondence.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(point_rows[0]))
        writer.writeheader(); writer.writerows(point_rows)

    by_edge = defaultdict(list)
    for row in distribution:
        by_edge[row["edge"]].append(row)
    multi_rows = []
    for edge, hits in sorted(by_edge.items()):
        if len(hits) < 2:
            continue
        for hit in sorted(hits, key=lambda row: int(row["rank_on_edge"])):
            multi_rows.append({
                "edge": edge, "rank_on_edge": hit["rank_on_edge"],
                "parameter": hit["parameter"],
                "component_index": hit["component_index"],
                "from_order": hit["from_order"], "to_order": hit["to_order"],
                "from_segment_id": hit["from_segment_id"],
                "to_segment_id": hit["to_segment_id"],
                "point_x": hit["point_x"], "point_y": hit["point_y"],
                "point_z": hit["point_z"],
            })
    with open("priority409-multi-point-edges.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(multi_rows[0]))
        writer.writeheader(); writer.writerows(multi_rows)

    counts = Counter(row["edge_hit_count"] for row in point_rows)
    summary = [{
        "adjacency_points": len(point_rows),
        "edge_hits": sum(row["edge_hit_count"] for row in point_rows),
        "unique_edges": len(by_edge),
        "points_by_edge_hit_count": ";".join(
            f"{key}:{counts[key]}" for key in sorted(counts)),
        "multi_point_edges": sum(len(hits) >= 2 for hits in by_edge.values()),
        "multi_point_edge_rows": len(multi_rows),
    }]
    with open("priority409-point-edge-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("adjacency_points", len(point_rows))
    print("edge_hits", summary[0]["edge_hits"])
    print("unique_edges", len(by_edge))
    print("points_by_edge_hit_count", summary[0]["points_by_edge_hit_count"])
    print("multi_point_edges", summary[0]["multi_point_edges"])


if __name__ == "__main__":
    main()
