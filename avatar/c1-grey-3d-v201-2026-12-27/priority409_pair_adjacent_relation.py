#!/usr/bin/env python3
"""Adjacent-face relations for 418 face occurrence pairs."""

import csv
from collections import Counter
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def read_csv(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def point_key(text):
    component, orders = text.split(":")
    first, second = orders.split("->")
    return component, first, second


def unified_parameter(record):
    parameter = Fraction(record["face_edge_parameter"])
    directed = tuple(map(int, record["face_directed_edge"].split("-")))
    undirected = tuple(map(int, record["undirected_edge"].split("-")))
    return parameter if directed == undirected else 1 - parameter


def main():
    faces = []
    with open("c1-grey-3d-v201.obj", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("f "):
                faces.append(tuple(int(part.split("/")[0]) - 1
                                   for part in line.split()[1:4]))
    records = {}
    for row in read_csv("priority409-adjacent-face-edges.csv"):
        key = (row["face"], row["component_index"],
               row["from_order"], row["to_order"])
        records[key] = row
    rows = []
    for pair in read_csv("priority409-face-edge-pairs.csv"):
        first = records[(pair["face"], *point_key(pair["first_point"]))]
        second = records[(pair["face"], *point_key(pair["second_point"]))]
        first_adjacent = int(first["adjacent_face"])
        second_adjacent = int(second["adjacent_face"])
        shared_adjacent = sorted(set(faces[first_adjacent])
                                 & set(faces[second_adjacent]))
        original_shared = ([int(value) for value in
                            pair["shared_face_vertices"].split(";")]
                           if pair["shared_face_vertices"] else [])
        same_adjacent = first_adjacent == second_adjacent
        first_unified = unified_parameter(first)
        second_unified = unified_parameter(second)
        order = ""
        difference = ""
        if same_adjacent:
            order = ("first_before_second" if first_unified < second_unified
                     else "second_before_first" if second_unified < first_unified
                     else "same_parameter")
            difference = frac(abs(first_unified - second_unified))
        rows.append({
            "face": pair["face"], "first_point": pair["first_point"],
            "second_point": pair["second_point"],
            "first_edge": pair["first_edge"], "second_edge": pair["second_edge"],
            "first_adjacent_face": first_adjacent,
            "second_adjacent_face": second_adjacent,
            "same_adjacent_face": str(same_adjacent).lower(),
            "original_shared_vertices": pair["shared_face_vertices"],
            "adjacent_shared_vertices": ";".join(map(str, shared_adjacent)),
            "adjacent_shared_matches_original": str(
                shared_adjacent == original_shared).lower(),
            "first_unified_edge_parameter": frac(first_unified),
            "second_unified_edge_parameter": frac(second_unified),
            "same_edge_order": order,
            "same_edge_parameter_difference": difference,
        })
    with open("priority409-pair-adjacent-relation.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    same = Counter(row["same_adjacent_face"] for row in rows)
    matches = Counter(row["adjacent_shared_matches_original"] for row in rows)
    summary = [{
        "pairs": len(rows),
        "same_adjacent_counts": ";".join(f"{key}:{same[key]}"
                                         for key in sorted(same)),
        "shared_match_counts": ";".join(f"{key}:{matches[key]}"
                                        for key in sorted(matches)),
    }]
    with open("priority409-pair-adjacent-summary.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)
    print("pairs", len(rows))
    print("same_adjacent_counts", summary[0]["same_adjacent_counts"])
    print("shared_match_counts", summary[0]["shared_match_counts"])


if __name__ == "__main__":
    main()
