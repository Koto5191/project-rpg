#!/usr/bin/env python3
"""Independent length/direction check using exact convex clipping."""

import csv
import math
import statistics
import sys
from collections import defaultdict

import cluster_geometry_check as clipping


def format_component(value):
    text = f"{value:.9f}"
    return "0.000000000" if text == "-0.000000000" else text


def canonical_direction(delta, length):
    direction = [float(value) / length for value in delta]
    for value in direction:
        if abs(value) > 1e-12:
            if value < 0:
                direction = [-component for component in direction]
            break
    return direction


def main():
    vertices, faces = clipping.load_obj_independently()
    hulls = [clipping.hull(face, vertices) for face in faces]
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        cause_rows = [
            row for row in csv.DictReader(handle) if row["category"] != "ordinary_shared_edge"
        ]

    expected = {}
    by_cluster = defaultdict(list)
    priority = defaultdict(list)
    for row in cause_rows:
        points = clipping.clipped_intersection_points(
            hulls[int(row["face1"])], hulls[int(row["face2"])]
        )
        if len(points) != 2:
            print("endpoint_count_error", row["face1"], row["face2"], len(points))
            return 1
        delta = tuple(points[1][axis] - points[0][axis] for axis in range(3))
        squared_length = sum(value * value for value in delta)
        length = math.sqrt(float(squared_length))
        direction = canonical_direction(delta, length)
        by_cluster[int(row["cluster_id"])].append((delta, direction, length))
        if row["category"] == "no_common_coordinate" and row["region"] == "nonmain-nonmain":
            if row["component_pair"] in ("foot_a_leg_a", "foot_b_leg_b"):
                priority["foot_leg"].append(length)
            elif row["component_pair"] == "face_face":
                priority["face_face"].append(length)
        expected[(int(row["face1"]), int(row["face2"]))] = (
            f"{float(squared_length):.12g}",
            f"{length:.9f}",
            format_component(direction[0]),
            format_component(direction[1]),
            format_component(direction[2]),
        )

    actual = {}
    duplicates = 0
    with open("segment-length-direction.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (int(row["face1"]), int(row["face2"]))
            if key in actual:
                duplicates += 1
            actual[key] = (
                row["squared_length"],
                row["length"],
                row["direction_x"],
                row["direction_y"],
                row["direction_z"],
            )

    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = {
        key for key in set(expected) & set(actual) if expected[key] != actual[key]
    }
    # Independent cluster summary from unrounded clipping values.
    # Direction: delta/length, sign canonicalized by first component with
    # absolute value > 1e-12 being positive. Parallel: exact Fraction
    # cross product of the two deltas is (0, 0, 0).
    independent_summary = {}
    for cluster_id in sorted(by_cluster):
        items = by_cluster[cluster_id]
        lengths = [item[2] for item in items]
        mean_direction = [sum(item[1][axis] for item in items) / len(items) for axis in range(3)]
        mean_norm = math.sqrt(sum(value * value for value in mean_direction))
        if mean_norm:
            mean_direction = [value / mean_norm for value in mean_direction]
        mean_abs_dot = sum(abs(sum(item[1][axis] * mean_direction[axis] for axis in range(3))) for item in items) / len(items)
        parallel_pairs = 0
        total_pairs = 0
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                total_pairs += 1
                a, b = items[i][0], items[j][0]
                cross = (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
                if cross == (0, 0, 0):
                    parallel_pairs += 1
        independent_summary[cluster_id] = {
            "cluster_id": str(cluster_id),
            "segments": str(len(items)),
            "length_min": f"{min(lengths):.9f}",
            "length_max": f"{max(lengths):.9f}",
            "length_mean": f"{sum(lengths)/len(lengths):.9f}",
            "length_median": f"{statistics.median(lengths):.9f}",
            "mean_abs_dot_to_cluster_direction": f"{mean_abs_dot:.9f}",
            "parallel_segment_pairs": str(parallel_pairs),
            "segment_pairs": str(total_pairs),
        }
    with open("segment-length-direction-summary-independent.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(next(iter(independent_summary.values()))))
        writer.writeheader()
        writer.writerows(independent_summary.values())
    actual_summary = {}
    summary_duplicates = 0
    with open("segment-length-direction-summary.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = int(row["cluster_id"])
            if key in actual_summary:
                summary_duplicates += 1
            actual_summary[key] = row
    summary_missing = set(independent_summary) - set(actual_summary)
    summary_extra = set(actual_summary) - set(independent_summary)
    summary_mismatches = {key for key in set(independent_summary) & set(actual_summary) if independent_summary[key] != actual_summary[key]}
    print("independent_clusters", len(independent_summary))
    print("summary_missing", len(summary_missing), "summary_extra", len(summary_extra), "summary_mismatches", len(summary_mismatches))
    print("summary_duplicate_rows", summary_duplicates)
    for label in ("foot_leg", "face_face"):
        values = priority[label]
        print("priority_409_" + label, len(values), f"{sum(values)/len(values):.9f}")
    print("independent_segments", len(expected))
    print("missing", len(missing), "extra", len(extra), "mismatches", len(mismatches))
    print("duplicate_rows", duplicates)
    failed = bool(missing or extra or mismatches or duplicates or summary_missing or summary_extra or summary_mismatches or summary_duplicates)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
