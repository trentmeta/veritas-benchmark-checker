"""Run from repository root: python3 validation/independent_oracle.py."""
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import ast
import json
import shutil
import subprocess
import sys

KEYS = ["exhaustive", "non_overlapping", "same_run_pool", "attempt_weighted"]
EXITS = {"compatible": 0, "incompatible": 1, "malformed": 2, "indeterminate": 3}


def values(record):
    displayed = record["percent"].strip("%")
    unit = Fraction(1, 10 ** len(displayed.partition(".")[2]))
    value = Fraction(displayed)
    n = record["denominator"]
    return {k for k in range(n + 1)
            if abs(Fraction(100 * k, n) - value) <= unit / 2
            and ("successes" not in record or k == record["successes"])}


def span(counts):
    return [min(counts), max(counts)] if counts else None


def validate(work):
    rng = Random(48551)
    tally = Counter()

    def run(payload, file_mode=False):
        if file_mode:
            (work / "input.json").write_text(payload, encoding="utf-8")
        process = subprocess.run(
            [sys.executable, "-IS", "checker.py", "input.json" if file_mode else "-"],
            cwd=work, input=None if file_mode else payload,
            text=True, capture_output=True, timeout=10)
        assert not process.stderr, process.stderr
        result = json.loads(process.stdout)
        assert process.returncode == EXITS[result["status"]], (payload, result)
        tally[result["status"]] += 1
        return result

    def rate(n, k):
        digits = rng.choices([0, 1, 2], [6, 3, 1])[0]
        percent = f"{100*k/n:.{digits}f}"
        if rng.random() < .15:
            percent = f"{rng.randrange(101)}"
        record = dict(denominator=n, percent=percent + ("%" if rng.random() < .3 else ""))
        if rng.random() < .35:
            record["successes"] = k if rng.random() < .8 else rng.randrange(n + 1)
        return record

    for i in range(240):
        ns = [rng.randrange(1, 191) for _ in range(rng.randrange(1, 5))]
        ks = [rng.randrange(n + 1) for n in ns]
        groups = [rate(n, k) for n, k in zip(ns, ks)]
        rng.shuffle(groups)
        headline = rate(sum(ns) + (rng.randrange(1, 4) if rng.random() < .08 else 0), sum(ks))
        assumptions = dict.fromkeys(KEYS, True)
        if i % 7 == 0:
            key = rng.choice(KEYS)
            if i % 2:
                assumptions.pop(key)
            else:
                assumptions[key] = rng.choice([False, None])
        payload = json.dumps(dict(headline=headline, groups=groups, assumptions=assumptions))
        result = run(payload, i % 9 == 0)
        sums = {sum(counts) for counts in product(*(values(g) for g in groups))}
        common = values(headline) & sums
        if any(assumptions.get(key) is not True for key in KEYS):
            expected = "indeterminate"
        elif headline["denominator"] == sum(ns) and common:
            expected = "compatible"
        else:
            expected = "incompatible"
        assert result["status"] == expected, (i, payload, result)
        assert result["common_count_range"] == (span(common) if expected == "compatible" else None), i
        assert result["group_success_count_sum_range"] == span(sums), i
        for actual, record in zip([result["headline"]] + result["groups"], [headline] + groups):
            raw = values({k: v for k, v in record.items() if k != "successes"})
            assert actual["feasible_count_range"] == span(values(record)), (i, record)
            assert actual["rounded_count_range"] == span(raw), (i, record)

    for payload in ["null", '{"groups":[]}', '{"x":NaN}', '{"a":0,"a":1}', "{", "[]", "{}"]:
        assert run(payload)["status"] == "malformed", payload
    assert tally == dict(compatible=90, incompatible=115, indeterminate=35, malformed=7), tally
    source = ast.parse((work / "checker.py").read_text(encoding="utf-8"))
    imports = {alias.name.split(".")[0] for node in ast.walk(source)
               if isinstance(node, ast.Import) for alias in node.names}
    imports.update(node.module.split(".")[0] for node in ast.walk(source)
                   if isinstance(node, ast.ImportFrom) and node.module)
    assert imports <= sys.stdlib_module_names, imports
    print(f"{sum(tally.values())} CLI cases passed (27 file, 220 stdin): {dict(tally)}")
    print("Static imports are stdlib only: " + ", ".join(sorted(imports)))


if __name__ == "__main__":
    with TemporaryDirectory(prefix="veritas-oracle-") as tmp:
        work = Path(tmp)
        shutil.copyfile(Path(__file__).resolve().parents[1] / "checker.py", work / "checker.py")
        validate(work)
