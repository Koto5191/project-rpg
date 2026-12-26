#!/usr/bin/env python3
"""Independent point-edge validation from OBJ and adjacency records."""

import csv
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def main():
    vertices = []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
    expected_points, all_hits = [], []
    for row in read_csv("priority409-traversal-adjacency.csv"):
        point = tuple(Fraction(row[f"shared_endpoint_{axis}"]) for axis in "xyz")
        hits = []
        for edge in row["shared_edges"].split(";"):
            if not edge:
                continue
            a, b = map(int, edge.split("-"))
            direction = sub(vertices[b], vertices[a])
            offset = sub(point, vertices[a])
            if cross(offset, direction) != (0, 0, 0):
                continue
            parameter = dot(offset, direction) / dot(direction, direction)
            if 0 <= parameter <= 1:
                hit = {"edge": edge, "parameter": parameter, "row": row,
                       "point": point}
                hits.append(hit); all_hits.append(hit)
        hits.sort(key=lambda hit: hit["edge"])
        edges = [tuple(map(int, hit["edge"].split("-"))) for hit in hits]
        shared_vertices = set()
        for first, second in combinations(edges, 2):
            shared_vertices.update(set(first) & set(second))
        expected_points.append({
            "component_index": row["component_index"],
            "from_order": row["from_order"], "to_order": row["to_order"],
            "from_segment_id": row["from_segment_id"],
            "to_segment_id": row["to_segment_id"],
            "point_x": row["shared_endpoint_x"],
            "point_y": row["shared_endpoint_y"],
            "point_z": row["shared_endpoint_z"],
            "edge_hit_count": str(len(hits)),
            "edges": ";".join(hit["edge"] for hit in hits),
            "edge_parameters": ";".join(
                f"{hit['edge']}:{frac(hit['parameter'])}" for hit in hits),
            "shared_vertices_among_hit_edges": ";".join(
                map(str, sorted(shared_vertices))),
        })
    by_edge = defaultdict(list)
    for hit in all_hits:
        by_edge[hit["edge"]].append(hit)
    expected_multi = []
    for edge in sorted(by_edge):
        hits = sorted(by_edge[edge], key=lambda hit: hit["parameter"])
        if len(hits) < 2:
            continue
        for rank, hit in enumerate(hits, 1):
            row = hit["row"]
            expected_multi.append({
                "edge": edge, "rank_on_edge": str(rank),
                "parameter": frac(hit["parameter"]),
                "component_index": row["component_index"],
                "from_order": row["from_order"], "to_order": row["to_order"],
                "from_segment_id": row["from_segment_id"],
                "to_segment_id": row["to_segment_id"],
                "point_x": frac(hit["point"][0]),
                "point_y": frac(hit["point"][1]),
                "point_z": frac(hit["point"][2]),
            })
    counts = Counter(int(row["edge_hit_count"]) for row in expected_points)
    expected_summary = [{
        "adjacency_points": str(len(expected_points)),
        "edge_hits": str(len(all_hits)),
        "unique_edges": str(len(by_edge)),
        "points_by_edge_hit_count": ";".join(
            f"{key}:{counts[key]}" for key in sorted(counts)),
        "multi_point_edges": str(sum(len(hits) >= 2
                                     for hits in by_edge.values())),
        "multi_point_edge_rows": str(len(expected_multi)),
    }]

    def compare(name, expected):
        actual = read_csv(name)
        expected_keys = [tuple(sorted(row.items())) for row in expected]
        actual_keys = [tuple(sorted(row.items())) for row in actual]
        missing = len(set(expected_keys) - set(actual_keys))
        extra = len(set(actual_keys) - set(expected_keys))
        mismatches = sum(a != b for a, b in zip(expected, actual))
        duplicates = len(actual_keys) - len(set(actual_keys))
        print(name, "missing", missing, "extra", extra,
              "mismatches", mismatches, "duplicate_rows", duplicates)
        return bool(missing or extra or mismatches or duplicates
                    or len(expected) != len(actual))

    failed = compare("priority409-point-edge-correspondence.csv", expected_points)
    failed |= compare("priority409-multi-point-edges.csv", expected_multi)
    failed |= compare("priority409-point-edge-summary.csv", expected_summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
