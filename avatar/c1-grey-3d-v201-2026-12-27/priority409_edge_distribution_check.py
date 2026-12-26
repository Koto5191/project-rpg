#!/usr/bin/env python3
"""Independent edge-distribution validation from OBJ and adjacency."""

import csv
import sys
from collections import defaultdict
from fractions import Fraction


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
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
    hits = []
    for row in read_csv("priority409-traversal-adjacency.csv"):
        point = tuple(Fraction(row[f"shared_endpoint_{axis}"]) for axis in "xyz")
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
                hits.append({
                    "edge": edge, "a": a, "b": b, "parameter": parameter,
                    "point": point, "component_index": row["component_index"],
                    "from_order": row["from_order"], "to_order": row["to_order"],
                    "from_segment_id": row["from_segment_id"],
                    "to_segment_id": row["to_segment_id"],
                })
    by_edge = defaultdict(list)
    for hit in hits:
        by_edge[hit["edge"]].append(hit)
    expected_points, expected_edges = [], []
    for edge in sorted(by_edge, key=lambda value: tuple(map(int, value.split("-")))):
        edge_hits = sorted(by_edge[edge], key=lambda hit: hit["parameter"])
        a, b = edge_hits[0]["a"], edge_hits[0]["b"]
        length_squared = dot(sub(vertices[b], vertices[a]),
                             sub(vertices[b], vertices[a]))
        for rank, hit in enumerate(edge_hits, 1):
            expected_points.append({
                "edge": edge, "edge_start_vertex": str(a),
                "edge_end_vertex": str(b), "rank_on_edge": str(rank),
                "points_on_edge": str(len(edge_hits)),
                "parameter": frac(hit["parameter"]),
                "distance_from_start_squared": frac(
                    hit["parameter"] ** 2 * length_squared),
                "distance_from_end_squared": frac(
                    (1 - hit["parameter"]) ** 2 * length_squared),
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
        parameters = [hit["parameter"] for hit in edge_hits]
        points = [hit["point"] for hit in edge_hits]
        expected_edges.append({
            "edge": edge, "points": str(len(edge_hits)),
            "unique_points": str(len(set(points))),
            "unique_parameters": str(len(set(parameters))),
            "duplicate_points": str(len(points) - len(set(points))),
            "parameter_min": frac(min(parameters)),
            "parameter_max": frac(max(parameters)),
            "parameter_gaps": ";".join(
                frac(parameters[i + 1] - parameters[i])
                for i in range(len(parameters) - 1)),
            "at_start": str(sum(p == 0 for p in parameters)),
            "at_end": str(sum(p == 1 for p in parameters)),
            "components": ";".join(sorted({h["component_index"]
                                           for h in edge_hits}, key=int)),
        })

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

    failed = compare("priority409-edge-distribution.csv", expected_points)
    failed |= compare("priority409-edge-distribution-summary.csv", expected_edges)
    print("independent_edge_hits", len(hits))
    print("independent_unique_edges", len(by_edge))
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
