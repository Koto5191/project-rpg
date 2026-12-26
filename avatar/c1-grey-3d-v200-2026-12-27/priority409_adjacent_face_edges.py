#!/usr/bin/env python3
"""Adjacent-face correspondence for face-edge occurrences."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def edge_parameter(point, vertices, first, second):
    direction = tuple(vertices[second][i] - vertices[first][i] for i in range(3))
    offset = tuple(point[i] - vertices[first][i] for i in range(3))
    return (sum(offset[i] * direction[i] for i in range(3))
            / sum(value * value for value in direction))


def directed_edge(face, undirected):
    for index in range(3):
        first, second = face[index], face[(index + 1) % 3]
        if {first, second} == set(undirected):
            return first, second
    raise ValueError("edge not in face")


def main():
    vertices, faces = [], []
    with open("c1-grey-3d-v200.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
            elif line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    edge_faces = defaultdict(list)
    for index, face in enumerate(faces):
        for edge in combinations(sorted(face), 2):
            edge_faces[edge].append(index)
    rows = []
    for row in read_csv("priority409-face-barycentric.csv"):
        point = tuple(Fraction(row[f"point_{axis}"]) for axis in "xyz")
        face_index = int(row["face"])
        undirected = tuple(sorted(map(int,
                                      row["identified_edge_or_vertex"].split("-"))))
        adjacent = [index for index in edge_faces[undirected]
                    if index != face_index]
        own_first, own_second = directed_edge(faces[face_index], undirected)
        own_parameter = edge_parameter(point, vertices, own_first, own_second)
        for adjacent_index in adjacent:
            adj_first, adj_second = directed_edge(faces[adjacent_index],
                                                  undirected)
            adj_parameter = edge_parameter(point, vertices,
                                           adj_first, adj_second)
            rows.append({
                "face": face_index, "adjacent_face": adjacent_index,
                "component_index": row["component_index"],
                "from_order": row["from_order"], "to_order": row["to_order"],
                "from_segment_id": row["from_segment_id"],
                "to_segment_id": row["to_segment_id"],
                "undirected_edge": f"{undirected[0]}-{undirected[1]}",
                "face_vertices": ";".join(map(str, faces[face_index])),
                "adjacent_face_vertices": ";".join(
                    map(str, faces[adjacent_index])),
                "face_directed_edge": f"{own_first}-{own_second}",
                "adjacent_directed_edge": f"{adj_first}-{adj_second}",
                "face_edge_parameter": frac(own_parameter),
                "adjacent_edge_parameter": frac(adj_parameter),
                "parameter_sum": frac(own_parameter + adj_parameter),
                "same_direction": str(
                    (own_first, own_second) == (adj_first, adj_second)).lower(),
            })
    with open("priority409-adjacent-face-edges.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    by_edge = defaultdict(list)
    for row in rows:
        by_edge[row["undirected_edge"]].append(row)
    edge_rows = [{
        "undirected_edge": edge, "record_count": len(items),
        "faces": ";".join(sorted({str(item["face"]) for item in items}, key=int)),
        "adjacency_points": ";".join(
            f"{item['component_index']}:{item['from_order']}->{item['to_order']}"
            for item in items),
        "components": ";".join(sorted({item["component_index"]
                                        for item in items}, key=int)),
    } for edge, items in sorted(by_edge.items())]
    with open("priority409-edge-record-groups.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(edge_rows[0]))
        writer.writeheader(); writer.writerows(edge_rows)
    pair_rows = []
    bary = read_csv("priority409-face-barycentric.csv")
    by_face = defaultdict(list)
    for row in bary:
        by_face[row["face"]].append(row)
    for face in sorted(by_face, key=int):
        for first, second in combinations(by_face[face], 2):
            first_edge = set(map(int, first["identified_edge_or_vertex"].split("-")))
            second_edge = set(map(int, second["identified_edge_or_vertex"].split("-")))
            pair_rows.append({
                "face": face,
                "first_point": f"{first['component_index']}:{first['from_order']}->{first['to_order']}",
                "second_point": f"{second['component_index']}:{second['from_order']}->{second['to_order']}",
                "first_edge": first["identified_edge_or_vertex"],
                "second_edge": second["identified_edge_or_vertex"],
                "shared_face_vertices": ";".join(
                    map(str, sorted(first_edge & second_edge))),
            })
    with open("priority409-face-edge-pairs.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(pair_rows[0]))
        writer.writeheader(); writer.writerows(pair_rows)
    directions = Counter(row["same_direction"] for row in rows)
    summary = [{
        "records": len(rows), "unique_edges": len(edge_rows),
        "face_edge_pairs": len(pair_rows),
        "same_direction_counts": ";".join(
            f"{key}:{directions[key]}" for key in sorted(directions)),
        "parameter_sum_one": sum(row["parameter_sum"] == "1/1" for row in rows),
    }]
    with open("priority409-adjacent-face-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("records", len(rows))
    print("unique_edges", len(edge_rows))
    print("face_edge_pairs", len(pair_rows))
    print("same_direction_counts", summary[0]["same_direction_counts"])


if __name__ == "__main__":
    main()
