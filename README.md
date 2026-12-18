# Veritas Benchmark Checker
Project by Trent (@trentmeta), with AI assistance · 2026-12-18

**Can the published breakdown and the headline rate come from the same pass counts?** Give the checker the displayed rates and the trial counts. It tests whether there is even one assignment of integer pass counts consistent with the tables, allowing for rounding.

## Try it
Python 3.10+, standard library only. Nothing to install once Python is available. No network, model calls, API keys or GPUs.

```sh
python3 checker.py examples/incompatible.json
python3 checker.py examples/compatible.json
python3 -m unittest discover -v
```

The first command is expected to return exit status 1; the second returns 0. For recorded output, see RELEASE-CHECK.txt.

Run the independent exhaustive-count oracle over 247 deterministic CLI cases with `python3 validation/independent_oracle.py` (seed 48551; no packages or network).

## What goes into a case

```json
{
  "headline": {"percent": "50.0", "denominator": 6},
  "groups": [
    {"name": "A", "percent": "33.3", "denominator": 3},
    {"name": "B", "percent": "66.7", "denominator": 3}
  ],
  "assumptions": {
    "exhaustive": true,
    "non_overlapping": true,
    "same_run_pool": true,
    "attempt_weighted": true
  }
}
```

Percentages are unsigned decimal strings (optional % suffix; up to 18 decimal places). Keep percentages as strings and preserve trailing zeroes, which identify the printed precision. Denominators count **binary attempts**, not benchmark tasks if each task was run more than once. A rate record may include an optional exact integer `successes`. The headline and every group must use the same binary outcome definition, the same rule for eligible attempts, and equal weight per attempt. A per-task macro-average is equivalent only when each task contributes the same number of eligible attempts and those task rates were not rounded before averaging. Truncation, pre-rounding, weighted scores, and non-binary metrics are outside scope. Mark an assumption false, null, or omit it if unknown. Do not use an assumed denominator to draw a public conclusion. Each group is identified by its `name`. Use `-` to read one JSON case from standard input.

## What the result means

- **Compatible (exit 0):** At least one integer total fits both the breakdown and headline under the assumptions. This does **not** verify the experiment or its raw data.
- **Incompatible (exit 1):** No common total, or a supplied rate is impossible by itself under its declared denominator, or an explicitly declared partition has inconsistent denominators. Read the reason; a certificate is conditional on the inputs.
- **Malformed (exit 2):** The input cannot be interpreted. Fix the data or schema.
- **Indeterminate (exit 3):** The same-pool comparison isn't justified, for example because the partition or attempt weighting is unresolved.

For a displayed rate (p) with (d) decimals, convert it to the integer (q=10^d p). With (n) attempts, the checker stays on the integer lattice: a possible success count (k) obeys `(2*q-1)*n <= 200*10^d*k <= (2*q+1)*n`. A tie on either edge is allowed so that an unknown nearest-rounding tie rule cannot create a false rejection. That can leave some false compatibilities when a stricter convention is known. Under a true partition, every integer from the sum of the group lower bounds to the sum of the upper bounds is attainable, so the test is interval overlap. This is an exact feasibility check, not a hypothesis test or confidence interval. The arithmetic is related to [GRIM](https://doi.org/10.1177/1948550616673876); no claim of method novelty.

## Demonstration

The example files are synthetic. In the incompatible case, the headline and group breakdown cannot share an integer pass total. The same comparison is withheld when the aggregation assumptions are not confirmed.

## Companion: rank uncertainty

[Paired rank intervals](rank-intervals/README.md) adds a separate checker for paired binary scores. Its [ARC demo](rank-intervals/arc/README.md) reproduces a case where the point order looks clear but the archived sample cannot separate any pair at the simultaneous 95% level.
