#!/usr/bin/env python3
"""Distribution of adjacency points along shared mesh edges."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def main():
    vertices = []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
    with open("priority409-shared-position.csv", newline="",
              encoding="utf-8") as handle:
        positions = list(csv.DictReader(handle))
    hits = []
    for row in positions:
        point = tuple(Fraction(row[f"shared_endpoint_{axis}"]) for axis in "xyz")
        for hit in row["shared_edge_hits"].split(";"):
            if not hit:
                continue
            edge, parameter = hit.rsplit(":", 1)
            a, b = map(int, edge.split("-"))
            parameter = Fraction(parameter)
            hits.append({
                "edge": edge, "edge_start_vertex": a, "edge_end_vertex": b,
                "parameter": parameter, "point": point,
                "component_index": row["component_index"],
                "from_order": row["from_order"], "to_order": row["to_order"],
                "from_segment_id": row["from_segment_id"],
                "to_segment_id": row["to_segment_id"],
            })
    by_edge = defaultdict(list)
    for hit in hits:
        by_edge[hit["edge"]].append(hit)
    point_rows = []
    for edge in sorted(by_edge, key=lambda value: tuple(map(int, value.split("-")))):
        edge_hits = sorted(by_edge[edge], key=lambda hit: hit["parameter"])
        a, b = edge_hits[0]["edge_start_vertex"], edge_hits[0]["edge_end_vertex"]
        edge_length_squared = sum((vertices[b][i] - vertices[a][i]) ** 2
                                  for i in range(3))
        for rank, hit in enumerate(edge_hits, 1):
            point_rows.append({
                "edge": edge, "edge_start_vertex": a, "edge_end_vertex": b,
                "rank_on_edge": rank, "points_on_edge": len(edge_hits),
                "parameter": frac(hit["parameter"]),
                "distance_from_start_squared": frac(
                    hit["parameter"] ** 2 * edge_length_squared),
                "distance_from_end_squared": frac(
                    (1 - hit["parameter"]) ** 2 * edge_length_squared),
                "at_start": str(hit["parameter"] == 0).lower(),
                "at_end": str(hit["parameter"] == 1).lower(),
                "component_index": hit["component_index"],
                "from_order": hit["from_order"], "to_order": hit["to_order"],
                "from_segment_id": hit["from_segment_id"],
                "to_segment_id": hit["to_segment_id"],
                "point_x": frac(hit["point"][0]),
                "point_y": frac(hit["point"][1]),
                "point_z": frac(hit["point"][2]),
            })
    with open("priority409-edge-distribution.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(point_rows[0]))
        writer.writeheader(); writer.writerows(point_rows)
    edge_rows = []
    for edge in sorted(by_edge, key=lambda value: tuple(map(int, value.split("-")))):
        edge_hits = sorted(by_edge[edge], key=lambda hit: hit["parameter"])
        parameters = [hit["parameter"] for hit in edge_hits]
        points = [hit["point"] for hit in edge_hits]
        gaps = [parameters[i + 1] - parameters[i]
                for i in range(len(parameters) - 1)]
        edge_rows.append({
            "edge": edge, "points": len(edge_hits),
            "unique_points": len(set(points)),
            "unique_parameters": len(set(parameters)),
            "duplicate_points": len(points) - len(set(points)),
            "parameter_min": frac(min(parameters)),
            "parameter_max": frac(max(parameters)),
            "parameter_gaps": ";".join(frac(gap) for gap in gaps),
            "at_start": sum(parameter == 0 for parameter in parameters),
            "at_end": sum(parameter == 1 for parameter in parameters),
            "components": ";".join(sorted({hit["component_index"]
                                           for hit in edge_hits}, key=int)),
        })
    with open("priority409-edge-distribution-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(edge_rows[0]))
        writer.writeheader(); writer.writerows(edge_rows)
    counts = Counter(len(edge_hits) for edge_hits in by_edge.values())
    print("adjacency_points", len(positions))
    print("edge_hits", len(hits))
    print("unique_edges", len(by_edge))
    print("points_per_edge", ";".join(f"{key}:{counts[key]}"
                                       for key in sorted(counts)))
    print("duplicate_points", sum(row["duplicate_points"] for row in edge_rows))
    print("at_start", sum(row["at_start"] for row in edge_rows))
    print("at_end", sum(row["at_end"] for row in edge_rows))


if __name__ == "__main__":
    main()
