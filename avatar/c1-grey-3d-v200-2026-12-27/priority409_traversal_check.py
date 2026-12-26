#!/usr/bin/env python3
"""Independent validation of priority-409 traversal order.

Route B does not repeat route A's walk. It validates coverage,
exact endpoint continuity, segment identity, cycle/path closure,
and summary fields directly against the exact endpoint records.
"""

import csv
import sys
from collections import Counter, defaultdict
from fractions import Fraction


def frac(value):
    return f"{value.numerator}/{value.denominator}"


def main():
    source = {}
    with open("priority409-endpoint-exact.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            points = tuple(
                tuple(Fraction(row[f"endpoint{index}_{axis}"]) for axis in "xyz")
                for index in (1, 2)
            )
            source[f"{row['face1']}-{row['face2']}"] = (row, points)
    rows = []
    with open("priority409-traversal.csv", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    ids = [row["segment_id"] for row in rows]
    missing = set(source) - set(ids)
    extra = set(ids) - set(source)
    duplicates = len(ids) - len(set(ids))
    mismatches = 0
    by_component = defaultdict(list)
    for row in rows:
        by_component[int(row["component_index"])].append(row)
        if row["segment_id"] not in source:
            continue
        source_row, points = source[row["segment_id"]]
        traversed = tuple(
            tuple(Fraction(row[f"{prefix}_{axis}"]) for axis in "xyz")
            for prefix in ("from", "to")
        )
        if set(traversed) != set(points):
            mismatches += 1
        if (row["face1"], row["face2"], row["cluster_id"], row["component_pair"]) != (
                source_row["face1"], source_row["face2"],
                source_row["cluster_id"], source_row["component_pair"]):
            mismatches += 1
    expected_summary = {}
    for component_index, component_rows in by_component.items():
        component_rows.sort(key=lambda row: int(row["order"]))
        if [int(row["order"]) for row in component_rows] != list(range(1, len(component_rows) + 1)):
            mismatches += 1
        for previous, current in zip(component_rows, component_rows[1:]):
            if tuple(previous[f"to_{axis}"] for axis in "xyz") != \
                    tuple(current[f"from_{axis}"] for axis in "xyz"):
                mismatches += 1
        points = set()
        for row in component_rows:
            for prefix in ("from", "to"):
                points.add(tuple(row[f"{prefix}_{axis}"] for axis in "xyz"))
        start = tuple(component_rows[0][f"from_{axis}"] for axis in "xyz")
        end = tuple(component_rows[-1][f"to_{axis}"] for axis in "xyz")
        expected_summary[component_index] = {
            "component_index": str(component_index),
            "component_pair": component_rows[0]["component_pair"],
            "segments": str(len(component_rows)),
            "endpoints": str(len(points)),
            "is_cycle": str(start == end).lower(),
            "start_x": start[0], "start_y": start[1], "start_z": start[2],
            "end_x": end[0], "end_y": end[1], "end_z": end[2],
        }
    actual_summary, summary_duplicates = {}, 0
    with open("priority409-traversal-summary.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = int(row["component_index"])
            summary_duplicates += key in actual_summary
            actual_summary[key] = row
    summary_missing = set(expected_summary) - set(actual_summary)
    summary_extra = set(actual_summary) - set(expected_summary)
    summary_mismatches = {
        key for key in set(expected_summary) & set(actual_summary)
        if expected_summary[key] != actual_summary[key]
    }
    print("independent_components", len(expected_summary))
    print("missing", len(missing), "extra", len(extra), "mismatches", mismatches)
    print("duplicate_rows", duplicates)
    print("summary_missing", len(summary_missing), "summary_extra", len(summary_extra),
          "summary_mismatches", len(summary_mismatches))
    print("summary_duplicate_rows", summary_duplicates)
    failed = bool(missing or extra or mismatches or duplicates or summary_missing
                  or summary_extra or summary_mismatches or summary_duplicates)
    print("FAIL" if failed else "MATCH")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
