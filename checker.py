#!/usr/bin/env python3
"""Audit rounded percentages of integer-success outcomes without dependencies."""

import argparse
import json
import re
import sys
from fractions import Fraction

ASSUMPTIONS = ("exhaustive", "non_overlapping", "same_run_pool", "attempt_weighted")
EXIT_CODES = {"compatible": 0, "incompatible": 1, "malformed": 2, "indeterminate": 3}
PERCENT = re.compile(r"([0-9]{1,3})(?:\.([0-9]{1,18}))?%?")


class InputError(ValueError):
    """The input does not conform to the checker schema."""


def matching_counts(percent, denominator):
    """Inclusive count bounds under nearest rounding, allowing either half-tie."""
    m = PERCENT.fullmatch(percent) if isinstance(percent, str) else None
    if not m:
        raise InputError("percent must be a decimal string, optionally ending in %, with at most 18 decimals")
    whole, digits = m.group(1), m.group(2) or ""
    unit = Fraction(1, 10 ** len(digits))
    value = Fraction(int(whole)) + int(digits or "0") * unit
    if not 0 <= value <= 100:
        raise InputError("percent must be between 0 and 100")
    low = max(0, (value - unit / 2) * denominator / 100)
    high = min(denominator, (value + unit / 2) * denominator / 100)
    lo, hi = low.__ceil__(), high.__floor__()
    return [lo, hi] if lo <= hi else None


def check_rate(record, path):
    if not isinstance(record, dict):
        raise InputError(f"{path} must be an object")
    if "name" in record and (not isinstance(record["name"], str) or not record["name"].strip()):
        raise InputError(f"{path}.name must be a nonempty string")
    n = record.get("denominator")
    if type(n) is not int or not 1 <= n <= 10**18:
        raise InputError(f"{path}.denominator must be an integer in 1..10^18")
    try:
        bounds = matching_counts(record.get("percent"), n)
    except InputError as exc:
        raise InputError(f"{path}.{exc}") from exc

    detail = {
        "name": record.get("name", path),
        "percent": record["percent"],
        "denominator": n,
        "rounded_count_range": bounds,
        "feasible_count_range": bounds,
    }
    problems = []
    if bounds is None:
        problems.append({"type": "individual_rate_impossible", "record": path})
    if "successes" in record:
        k = record["successes"]
        if type(k) is not int or not 0 <= k <= n:
            raise InputError(f"{path}.successes must be an integer in 0..denominator")
        detail["exact_successes"] = k
        if bounds is None or not bounds[0] <= k <= bounds[1]:
            detail["feasible_count_range"] = None
            problems.append({"type": "exact_success_count_conflict", "record": path})
        else:
            detail["feasible_count_range"] = [k, k]
    return detail, problems


def audit(document):
    """Check compatibility, not correctness, of an aggregate and its strata."""
    if not isinstance(document, dict):
        raise InputError("input must be an object")
    groups = document.get("groups")
    if not isinstance(groups, list) or not groups:
        raise InputError("groups must be a nonempty array")
    assumptions = document.get("assumptions", {})
    if not isinstance(assumptions, dict):
        raise InputError("assumptions must be an object")
    for key in ASSUMPTIONS:
        val = assumptions.get(key)
        if val is not None and type(val) is not bool:
            raise InputError(f"assumptions.{key} must be true, false, or null")
    not_confirmed = [key for key in ASSUMPTIONS if assumptions.get(key) is not True]

    headline, problems = check_rate(document.get("headline"), "headline")
    records = []
    for i, g in enumerate(groups):
        summary, issues = check_rate(g, f"groups[{i}]")
        records.append(summary)
        problems.extend(issues)
    group_n = sum(g["denominator"] for g in records)
    bounds = [g["feasible_count_range"] for g in records]
    group_counts = ([sum(lo for lo, hi in bounds), sum(hi for lo, hi in bounds)]
                    if all(b is not None for b in bounds) else None)

    result = {
        "headline": headline,
        "groups": records,
        "assumptions": {k: assumptions.get(k) for k in ASSUMPTIONS},
        "unconfirmed_assumptions": not_confirmed,
        "group_denominator_sum": group_n,
        "group_success_count_sum_range": group_counts,
        "common_count_range": None,
        "issues": problems,
    }

    # Do not call an issue an aggregate mismatch if an individual input alone
    # is already infeasible or if the sets do not form one declared partition.
    if not_confirmed:
        result.update(status="indeterminate", reason="The group relationship or attempt weighting is not confirmed; no grouped comparison made.")
    elif problems:
        result.update(status="incompatible", reason="One or more individual rates or exact counts are infeasible; no grouped comparison made.")
    elif group_n != headline["denominator"]:
        problems.append({"type": "declared_denominator_mismatch"})
        result.update(status="incompatible", reason="The declared partition denominators do not sum to the headline denominator.")
    else:
        headline_lo, headline_hi = headline["feasible_count_range"]
        lo = max(group_counts[0], headline_lo)
        hi = min(group_counts[1], headline_hi)
        if lo > hi:
            problems.append({"type": "grouped_headline_incompatible"})
            result.update(status="incompatible",
                          reason="The grouped and headline count ranges are disjoint under the declared assumptions; this does not identify which value is wrong.")
        else:
            result.update(status="compatible", common_count_range=[lo, hi],
                          reason="At least one integer count fits all supplied rates; this does not verify the underlying results.")
    return result


def unique_object(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise InputError(f"duplicate JSON key: {k!r}")
        result[k] = v
    return result


def reject_constant(value):
    raise InputError(f"non-JSON numeric constant: {value}")


def malformed(message):
    return {"status": "malformed", "reason": message}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="input JSON file, or - to read standard input")
    args = parser.parse_args(argv)
    try:
        source = sys.stdin.read() if args.file == "-" else read_file(args.file)
        data = json.loads(source, object_pairs_hook=unique_object, parse_constant=reject_constant)
        result = audit(data)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        result = malformed(str(exc))
    print(json.dumps(result, indent=2))
    return EXIT_CODES[result["status"]]


def read_file(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    raise SystemExit(main())

