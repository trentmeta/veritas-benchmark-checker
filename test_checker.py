import copy
import json
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from checker import InputError, audit, matching_counts

ROOT = Path(__file__).resolve().parent


def cli(args, **kwargs):
    return subprocess.run([sys.executable, str(ROOT / "checker.py"), *args],
                          text=True, capture_output=True, check=False, **kwargs)


def fixture(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))


class IntegerRoundingTests(unittest.TestCase):
    def test_ties_and_boundaries_are_inclusive(self):
        self.assertEqual(matching_counts("31.2%", 16), [5, 5])
        self.assertEqual(matching_counts("31.3", 16), [5, 5])
        self.assertEqual(matching_counts("0", 200), [0, 1])
        self.assertEqual(matching_counts("100", 200), [199, 200])
        self.assertIsNone(matching_counts("0.1", 100))

    def test_small_denominators_against_exact_brute_force(self):
        for n in range(1, 21):
            for digits, scale in [(0, 1), (1, 10), (2, 100)]:
                # Test every exact success rate and one near each rounding half-tie.
                probes = {0, 100 * scale}
                for k in range(n + 1):
                    rate_in_print_units = Fraction(k * 100 * scale, n)
                    nearest_floor = rate_in_print_units.__floor__()
                    probes.update(x for x in range(nearest_floor - 1, nearest_floor + 3)
                                  if 0 <= x <= 100 * scale)
                for p in probes:
                    head, tail = divmod(p, scale)
                    raw = str(head) if digits == 0 else f"{head}.{tail:0{digits}d}"
                    brute = [k for k in range(n + 1) if abs(Fraction(k * 100, n) - Fraction(p, scale)) * 2 <= Fraction(1, scale)]
                    self.assertEqual(matching_counts(raw, n),
                                     [brute[0], brute[-1]] if brute else None, (n, raw))

    def test_reject_non_decimal_percent(self):
        for val in (0.1, "1e1", "-0.1", "", " 20.0 ", "100.1", "1."):
            with self.subTest(val=val), self.assertRaises(InputError):
                matching_counts(val, 10)


class AuditTests(unittest.TestCase):
    def test_compatible_not_proven_correct(self):
        out = audit(fixture("compatible"))
        self.assertEqual(out["status"], "compatible")
        self.assertEqual(out["common_count_range"], [57, 57])

    def test_combined_mismatch_and_no_fault_assignment(self):
        out = audit(fixture("incompatible"))
        self.assertEqual(out["group_success_count_sum_range"], [57, 57])
        self.assertEqual(out["headline"]["feasible_count_range"], [55, 55])
        self.assertEqual(out["issues"][0]["type"], "grouped_headline_incompatible")

    def test_individual_impossibility_distinct(self):
        d = fixture("compatible")
        d["headline"]["percent"] = "57.01"
        out = audit(d)
        self.assertEqual(out["issues"], [{"type":"individual_rate_impossible", "record":"headline"}])
        self.assertEqual(out["status"], "incompatible")
        d["assumptions"]["same_run_pool"] = False
        out = audit(d)
        self.assertEqual(out["status"], "indeterminate")
        self.assertEqual(out["issues"][0]["type"], "individual_rate_impossible")

    def test_count_conflict(self):
        d = fixture("compatible")
        d["groups"][0]["successes"] = 25
        out = audit(d)
        self.assertIsNone(out["group_success_count_sum_range"])
        self.assertEqual(out["issues"][0]["type"], "exact_success_count_conflict")

    def test_allowed_exact_success_count_tightens_interval(self):
        d = {"headline": {"percent":"50", "denominator":201, "successes":100},
             "groups":[{"percent":"50", "denominator":200, "successes":100},
                       {"percent":"0", "denominator":1}],
             "assumptions":fixture("compatible")["assumptions"]}
        out = audit(d)
        self.assertEqual(out["groups"][0]["rounded_count_range"], [99, 101])
        self.assertEqual(out["groups"][0]["feasible_count_range"], [100, 100])
        self.assertEqual(out["common_count_range"], [100, 100])

    def test_differing_denominator_sum(self):
        d = fixture("compatible")
        d["headline"].update(percent="59.38", denominator=96)
        out = audit(d)
        self.assertEqual(out["issues"][0]["type"], "declared_denominator_mismatch")

    def test_missing_false_and_null_assumptions(self):
        for replacement in (None, False, "missing"):
            d = fixture("incompatible")
            if replacement == "missing":
                del d["assumptions"]
            else:
                d["assumptions"]["non_overlapping"] = replacement
            self.assertEqual(audit(d)["status"], "indeterminate")

    def test_unknown_macro_or_attempt_weighting_cannot_flag_group_mismatch(self):
        for weight in (None, False):
            d = fixture("incompatible")
            d["assumptions"]["attempt_weighted"] = weight
            out = audit(d)
            self.assertEqual(out["status"], "indeterminate")
            self.assertEqual(out["issues"], [])

    def test_schema_errors(self):
        source = fixture("compatible")
        for key, field, replacement in [
            ("headline","denominator", True), ("headline","denominator", 0),
            ("headline","denominator", 10.0), ("headline","successes", 101),
            ("headline","successes", False), ("headline","percent", 57),
            ("assumptions","same_run_pool","true"),
        ]:
            d = copy.deepcopy(source)
            d[key][field] = replacement
            with self.subTest(key=key, field=field, value=replacement), self.assertRaises(InputError):
                audit(d)


class CLITests(unittest.TestCase):
    def test_each_named_fixture_exit_status(self):
        for name, code in [("compatible", 0), ("incompatible", 1), ("indeterminate", 3)]:
            r = cli([str(ROOT / "examples" / f"{name}.json")])
            self.assertEqual((r.returncode, json.loads(r.stdout)["status"]), (code, name))
            self.assertEqual(r.stderr, "")

    def test_stdin_malformed_and_duplicate_keys(self):
        for v in ("{", '{"headline":1, "headline":2}', '{"headline": NaN}'):
            r = cli(["-"], input=v)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(json.loads(r.stdout)["status"], "malformed")
            self.assertEqual(r.stderr, "")

    def test_missing_path(self):
        with TemporaryDirectory() as folder:
            r = cli([str(Path(folder) / "no.json")])
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stdout)["status"], "malformed")


if __name__ == "__main__":
    unittest.main()

