#!/usr/bin/env python3
"""Length and direction of every non-ordinary intersection segment."""

import csv
import math
import statistics
from collections import defaultdict

import cluster_geometry as cg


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
    vertices, faces = cg.load_obj()
    hulls = [cg.hull(face, vertices) for face in faces]
    with open("segment-overlap-cause.csv", newline="", encoding="utf-8") as handle:
        cause_rows = [
            row for row in csv.DictReader(handle) if row["category"] != "ordinary_shared_edge"
        ]

    detail_rows = []
    by_cluster = defaultdict(list)
    for row in cause_rows:
        points = cg.intersection_points(
            hulls[int(row["face1"])], hulls[int(row["face2"])]
        )
        if len(points) != 2:
            raise ValueError(f"expected two endpoints, got {len(points)}")
        delta = tuple(points[1][axis] - points[0][axis] for axis in range(3))
        squared_length = sum(value * value for value in delta)
        length = math.sqrt(float(squared_length))
        direction = canonical_direction(delta, length)
        detail = {
            "face1": row["face1"],
            "face2": row["face2"],
            "cluster_id": row["cluster_id"],
            "category": row["category"],
            "region": row["region"],
            "component_pair": row["component_pair"],
            "squared_length": f"{float(squared_length):.12g}",
            "length": f"{length:.9f}",
            "direction_x": format_component(direction[0]),
            "direction_y": format_component(direction[1]),
            "direction_z": format_component(direction[2]),
        }
        detail_rows.append(detail)
        by_cluster[int(row["cluster_id"])].append((detail, delta, direction, length))

    with open("segment-length-direction.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(detail_rows[0]))
        writer.writeheader()
        writer.writerows(detail_rows)

    summary_rows = []
    for cluster_id in sorted(by_cluster):
        items = by_cluster[cluster_id]
        lengths = [item[3] for item in items]
        mean_direction = [
            sum(item[2][axis] for item in items) / len(items) for axis in range(3)
        ]
        mean_norm = math.sqrt(sum(value * value for value in mean_direction))
        if mean_norm:
            mean_direction = [value / mean_norm for value in mean_direction]
        mean_abs_dot = sum(
            abs(sum(item[2][axis] * mean_direction[axis] for axis in range(3)))
            for item in items
        ) / len(items)
        parallel_pairs = 0
        total_pairs = 0
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                total_pairs += 1
                if cg.cross(items[i][1], items[j][1]) == (0, 0, 0):
                    parallel_pairs += 1
        summary_rows.append(
            {
                "cluster_id": cluster_id,
                "segments": len(items),
                "length_min": f"{min(lengths):.9f}",
                "length_max": f"{max(lengths):.9f}",
                "length_mean": f"{sum(lengths) / len(lengths):.9f}",
                "length_median": f"{statistics.median(lengths):.9f}",
                "mean_abs_dot_to_cluster_direction": f"{mean_abs_dot:.9f}",
                "parallel_segment_pairs": parallel_pairs,
                "segment_pairs": total_pairs,
            }
        )

    with open(
        "segment-length-direction-summary.csv", "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)

    lengths = [float(row["length"]) for row in detail_rows]
    print("segments", len(detail_rows))
    print("clusters", len(summary_rows))
    print("length_min", f"{min(lengths):.9f}")
    print("length_max", f"{max(lengths):.9f}")
    print("length_mean", f"{sum(lengths) / len(lengths):.9f}")
    print("length_median", f"{statistics.median(lengths):.9f}")
    for label, component_pairs in [
        ("priority_409_foot_leg", ("foot_a_leg_a", "foot_b_leg_b")),
        ("priority_409_face_face", ("face_face",)),
    ]:
        selected = [
            float(row["length"])
            for row in detail_rows
            if row["category"] == "no_common_coordinate"
            and row["region"] == "nonmain-nonmain"
            and row["component_pair"] in component_pairs
        ]
        print(label, len(selected), f"{sum(selected) / len(selected):.9f}")


if __name__ == "__main__":
    main()
