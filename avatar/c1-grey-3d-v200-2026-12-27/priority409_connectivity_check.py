#!/usr/bin/env python3
"""Independent BFS check of priority-409 endpoint connectivity."""

import csv
import sys
from collections import Counter, defaultdict, deque
from fractions import Fraction


def load_segments():
    segments = []
    with open("priority409-endpoint-exact.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            points = tuple(
                tuple(Fraction(row[f"endpoint{index}_{axis}"]) for axis in "xyz")
                for index in (1, 2)
            )
            segments.append({"cluster_id": int(row["cluster_id"]),
                             "component_pair": row["component_pair"], "points": points})
    return segments


def summarize(segments):
    adjacency = defaultdict(list)
    degrees = Counter()
    for segment in segments:
        a, b = segment["points"]
        adjacency[a].append(b)
        adjacency[b].append(a)
        degrees[a] += 1
        degrees[b] += 1
    unseen = set(adjacency)
    component_endpoints, component_segments = [], []
    while unseen:
        start = unseen.pop()
        queue, component = deque([start]), {start}
        while queue:
            point = queue.popleft()
            for neighbor in adjacency[point]:
                if neighbor not in component:
                    component.add(neighbor)
                    queue.append(neighbor)
        unseen -= component
        component_endpoints.append(len(component))
        component_segments.append(sum(segment["points"][0] in component for segment in segments))
    return {
        "segments": str(len(segments)),
        "unique_endpoints": str(len(degrees)),
        "connected_components": str(len(component_endpoints)),
        "degree_distribution": ";".join(f"{d}:{c}" for d, c in sorted(Counter(degrees.values()).items())),
        "component_segment_counts": ";".join(str(c) for c in sorted(component_segments, reverse=True)),
        "component_endpoint_counts": ";".join(str(c) for c in sorted(component_endpoints, reverse=True)),
        "shared_endpoints": str(sum(count > 1 for count in degrees.values())),
        "max_degree": str(max(degrees.values()) if degrees else 0),
    }


def main():
    segments = load_segments()
    by_cluster = defaultdict(list)
    for segment in segments:
        by_cluster[segment["cluster_id"]].append(segment)
    expected = {}
    for cluster_id in sorted(by_cluster):
        expected[f"cluster_{cluster_id}"] = {"scope": f"cluster_{cluster_id}",
                                             "cluster_id": str(cluster_id),
                                             **summarize(by_cluster[cluster_id])}
    expected["all_priority_409"] = {"scope": "all_priority_409", "cluster_id": "",
                                    **summarize(segments)}
    for component in sorted({s["component_pair"] for s in segments}):
        subset = [s for s in segments if s["component_pair"] == component]
        expected[component] = {"scope": component, "cluster_id": "", **summarize(subset)}
    actual, duplicates = {}, 0
    with open("priority409-connectivity.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            duplicates += row["scope"] in actual
            actual[row["scope"]] = row
    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    mismatches = {k for k in set(expected) & set(actual) if expected[k] != actual[k]}
    print("independent_scopes", len(expected))
    print("missing", len(missing), "extra", len(extra), "mismatches", len(mismatches))
    print("duplicate_rows", duplicates)
    failed = bool(missing or extra or mismatches or duplicates)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
