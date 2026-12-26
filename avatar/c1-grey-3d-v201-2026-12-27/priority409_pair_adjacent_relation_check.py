#!/usr/bin/env python3
"""Independent pair adjacent-relation validation."""

import csv
import sys
from collections import Counter
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main():
    vertices, faces = [], []
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append(tuple(Fraction(part) for part in line.split()[1:4]))
            elif line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    bary = {}
    for row in read_csv("priority409-face-barycentric.csv"):
        key = (row["face"], row["component_index"],
               row["from_order"], row["to_order"])
        bary[key] = row

    def adjacent_and_parameter(face_text, point_text, edge_text):
        component, orders = point_text.split(":")
        first_order, second_order = orders.split("->")
        row = bary[(face_text, component, first_order, second_order)]
        point = tuple(Fraction(row[f"point_{axis}"]) for axis in "xyz")
        edge = tuple(sorted(map(int, edge_text.split("-"))))
        adjacent = [index for index, face in enumerate(faces)
                    if index != int(face_text)
                    and edge[0] in face and edge[1] in face]
        assert len(adjacent) == 1
        axis = max(range(3), key=lambda i: abs(vertices[edge[1]][i]
                                               - vertices[edge[0]][i]))
        parameter = ((point[axis] - vertices[edge[0]][axis])
                     / (vertices[edge[1]][axis] - vertices[edge[0]][axis]))
        return adjacent[0], parameter

    rows = []
    for pair in read_csv("priority409-face-edge-pairs.csv"):
        first_adjacent, first_parameter = adjacent_and_parameter(
            pair["face"], pair["first_point"], pair["first_edge"])
        second_adjacent, second_parameter = adjacent_and_parameter(
            pair["face"], pair["second_point"], pair["second_edge"])
        shared_adjacent = sorted(set(faces[first_adjacent])
                                 & set(faces[second_adjacent]))
        original_shared = ([int(value) for value in
                            pair["shared_face_vertices"].split(";")]
                           if pair["shared_face_vertices"] else [])
        same_adjacent = first_adjacent == second_adjacent
        order = difference = ""
        if same_adjacent:
            order = ("first_before_second" if first_parameter < second_parameter
                     else "second_before_first"
                     if second_parameter < first_parameter
                     else "same_parameter")
            difference = frac(abs(first_parameter - second_parameter))
        rows.append({
            "face": pair["face"], "first_point": pair["first_point"],
            "second_point": pair["second_point"],
            "first_edge": pair["first_edge"], "second_edge": pair["second_edge"],
            "first_adjacent_face": str(first_adjacent),
            "second_adjacent_face": str(second_adjacent),
            "same_adjacent_face": str(same_adjacent).lower(),
            "original_shared_vertices": pair["shared_face_vertices"],
            "adjacent_shared_vertices": ";".join(map(str, shared_adjacent)),
            "adjacent_shared_matches_original": str(
                shared_adjacent == original_shared).lower(),
            "first_unified_edge_parameter": frac(first_parameter),
            "second_unified_edge_parameter": frac(second_parameter),
            "same_edge_order": order,
            "same_edge_parameter_difference": difference,
        })
    same = Counter(row["same_adjacent_face"] for row in rows)
    matches = Counter(row["adjacent_shared_matches_original"] for row in rows)
    summary = [{
        "pairs": str(len(rows)),
        "same_adjacent_counts": ";".join(f"{key}:{same[key]}"
                                         for key in sorted(same)),
        "shared_match_counts": ";".join(f"{key}:{matches[key]}"
                                        for key in sorted(matches)),
    }]

    def compare(name, wanted):
        actual = read_csv(name)
        wanted_keys = [tuple(sorted(row.items())) for row in wanted]
        actual_keys = [tuple(sorted(row.items())) for row in actual]
        missing = len(set(wanted_keys) - set(actual_keys))
        extra = len(set(actual_keys) - set(wanted_keys))
        mismatches = sum(a != b for a, b in zip(wanted, actual))
        duplicates = len(actual_keys) - len(set(actual_keys))
        print(name, "missing", missing, "extra", extra,
              "mismatches", mismatches, "duplicate_rows", duplicates)
        return bool(missing or extra or mismatches or duplicates
                    or len(wanted) != len(actual))

    failed = compare("priority409-pair-adjacent-relation.csv", rows)
    failed |= compare("priority409-pair-adjacent-summary.csv", summary)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
