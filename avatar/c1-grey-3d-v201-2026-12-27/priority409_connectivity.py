#!/usr/bin/env python3
"""Exact endpoint-connectivity audit for the priority 409 segments.

Segments are graph edges between their exact rational endpoints.
Route A uses union-find over exact endpoint coordinates and reports,
per cluster and overall, unique endpoints, connected components,
endpoint degree distribution, and component segment counts.
No cause, design-intent, or repair conclusion is drawn.
"""

import csv
from collections import Counter, defaultdict
from fractions import Fraction


def load_segments():
    segments = []
    with open("priority409-endpoint-exact.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            points = []
            for index in (1, 2):
                points.append(tuple(Fraction(row[f"endpoint{index}_{axis}"]) for axis in "xyz"))
            segments.append({
                "face1": int(row["face1"]), "face2": int(row["face2"]),
                "cluster_id": int(row["cluster_id"]),
                "component_pair": row["component_pair"], "points": tuple(points),
            })
    return segments


def summarize(segments):
    parent = {}

    def find(point):
        parent.setdefault(point, point)
        while parent[point] != point:
            parent[point] = parent[parent[point]]
            point = parent[point]
        return point

    degrees = Counter()
    for segment in segments:
        a, b = segment["points"]
        degrees[a] += 1
        degrees[b] += 1
        root_a, root_b = find(a), find(b)
        if root_a != root_b:
            parent[root_b] = root_a
    components = Counter(find(point) for point in degrees)
    component_segments = Counter(find(segment["points"][0]) for segment in segments)
    return {
        "segments": len(segments),
        "unique_endpoints": len(degrees),
        "connected_components": len(components),
        "degree_distribution": ";".join(f"{d}:{c}" for d, c in sorted(Counter(degrees.values()).items())),
        "component_segment_counts": ";".join(str(c) for c in sorted(component_segments.values(), reverse=True)),
        "component_endpoint_counts": ";".join(str(c) for c in sorted(components.values(), reverse=True)),
        "shared_endpoints": sum(count > 1 for count in degrees.values()),
        "max_degree": max(degrees.values()) if degrees else 0,
    }


def main():
    segments = load_segments()
    by_cluster = defaultdict(list)
    for segment in segments:
        by_cluster[segment["cluster_id"]].append(segment)
    rows = []
    for cluster_id in sorted(by_cluster):
        summary = summarize(by_cluster[cluster_id])
        rows.append({"scope": f"cluster_{cluster_id}", "cluster_id": cluster_id, **summary})
    rows.append({"scope": "all_priority_409", "cluster_id": "", **summarize(segments)})
    for component in sorted({s["component_pair"] for s in segments}):
        subset = [s for s in segments if s["component_pair"] == component]
        rows.append({"scope": component, "cluster_id": "", **summarize(subset)})
    with open("priority409-connectivity.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    overall = rows[len(by_cluster)]
    print("priority_409_segments", overall["segments"])
    print("unique_endpoints", overall["unique_endpoints"])
    print("connected_components", overall["connected_components"])
    print("degree_distribution", overall["degree_distribution"])
    print("shared_endpoints", overall["shared_endpoints"])
    print("max_degree", overall["max_degree"])


if __name__ == "__main__":
    main()
