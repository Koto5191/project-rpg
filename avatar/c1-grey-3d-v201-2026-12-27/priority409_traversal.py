#!/usr/bin/env python3
"""Restore traversal order for the five priority-409 components.

Each component is a cycle or a path under exact endpoint equality.
Route A starts a cycle at its lexicographically smallest exact
endpoint and chooses the smaller neighboring segment ID first; a path
starts at its lexicographically smaller degree-1 endpoint.
"""

import csv
from collections import defaultdict
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def load_segments():
    segments = []
    with open("priority409-endpoint-exact.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            points = tuple(
                tuple(Fraction(row[f"endpoint{index}_{axis}"]) for axis in "xyz")
                for index in (1, 2)
            )
            segments.append({
                "segment_id": f"{row['face1']}-{row['face2']}",
                "face1": int(row["face1"]), "face2": int(row["face2"]),
                "cluster_id": int(row["cluster_id"]),
                "component_pair": row["component_pair"], "points": points,
            })
    return segments


def main():
    segments = load_segments()
    adjacency = defaultdict(list)
    for segment in segments:
        a, b = segment["points"]
        adjacency[a].append((b, segment))
        adjacency[b].append((a, segment))
    unseen_segments = {segment["segment_id"] for segment in segments}
    unseen_points = set(adjacency)
    order_rows, summary_rows = [], []
    component_index = 0
    while unseen_points:
        component_index += 1
        # Find this component's points first.
        seed = min(unseen_points)
        stack, component_points = [seed], set()
        while stack:
            point = stack.pop()
            if point in component_points:
                continue
            component_points.add(point)
            stack.extend(neighbor for neighbor, _ in adjacency[point])
        unseen_points -= component_points
        degree_one = sorted(point for point in component_points if len(adjacency[point]) == 1)
        is_cycle = not degree_one
        start = min(component_points) if is_cycle else degree_one[0]
        current, previous_segment = start, None
        traversed = []
        while True:
            candidates = [(neighbor, segment) for neighbor, segment in adjacency[current]
                          if segment["segment_id"] != previous_segment]
            if not candidates:
                break
            if previous_segment is None and len(candidates) > 1:
                candidates.sort(key=lambda item: (item[1]["face1"], item[1]["face2"]))
            neighbor, segment = candidates[0]
            traversed.append((current, neighbor, segment))
            unseen_segments.remove(segment["segment_id"])
            previous_segment = segment["segment_id"]
            current = neighbor
            if current == start:
                break
        for order, (a, b, segment) in enumerate(traversed, 1):
            row = {
                "component_index": component_index, "order": order,
                "segment_id": segment["segment_id"], "face1": segment["face1"],
                "face2": segment["face2"], "cluster_id": segment["cluster_id"],
                "component_pair": segment["component_pair"],
            }
            for prefix, point in (("from", a), ("to", b)):
                for axis, value in zip("xyz", point):
                    row[f"{prefix}_{axis}"] = frac(value)
            order_rows.append(row)
        summary_rows.append({
            "component_index": component_index,
            "component_pair": traversed[0][2]["component_pair"],
            "segments": len(traversed), "endpoints": len(component_points),
            "is_cycle": str(is_cycle).lower(),
            "start_x": frac(start[0]), "start_y": frac(start[1]), "start_z": frac(start[2]),
            "end_x": frac(current[0]), "end_y": frac(current[1]), "end_z": frac(current[2]),
        })
    assert not unseen_segments
    with open("priority409-traversal.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(order_rows[0]))
        writer.writeheader(); writer.writerows(order_rows)
    with open("priority409-traversal-summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        writer.writeheader(); writer.writerows(summary_rows)
    print("components", len(summary_rows))
    print("traversed_segments", len(order_rows))
    print("unused_segments", len(unseen_segments))
    for row in summary_rows:
        print(row["component_index"], row["component_pair"], row["segments"],
              row["endpoints"], row["is_cycle"])


if __name__ == "__main__":
    main()
