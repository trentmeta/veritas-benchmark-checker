# ARC archive: a finite-population demonstration

We locked four checkpoint scores on the original-wording ARC matrix from [anchor-dif v1.0.0](https://github.com/DoriaXiao/anchor-dif/releases/tag/v1.0.0), derived from [ConStat](https://github.com/eth-sri/ConStat). All 1,000 archived rows were complete. A single uniform sample of 240 distinct questions was drawn, recorded before analysis, and compared with the fixed full-cohort ranks.

| Model | Correct out of 240 sampled | Simultaneous 95% rank interval | Correct out of 1,000 archived | Archive rank |
|---|---:|---|---:|---:|
| Llama 3 8B Instruct | 149 | 1–4 | 612 | 1 |
| Phi-2 | 147 | 1–4 | 587 | 2 |
| Gemma 1.1 7B IT | 139 | 1–4 | 581 | 3 |
| Qwen 1.5 7B Chat | 137 | 1–4 | 556 | 4 |

The point-order happened to match the census, but that is hindsight. No pair cleared the simultaneous threshold on the draw; the smallest unadjusted p-value was 0.05373. This is a scope-limited negative result, not evidence those models have equal accuracy. One sample in which all four ranks are covered is not a measurement of 95% coverage.

## Why the finite confidence claim is appropriate

For any ordered pair let D be the number of discordant items in the population and d the number seen in the uniform fixed-size sample. Conditional on d, the draws from the discordant items form a uniform d-subset of the D items. If the focal model is no better overall, there are at most floor(D/2) focal wins. The conditional hypergeometric tail at that maximum win count is therefore a valid upper-tail p-value for each fixed D. Maximize over every feasible D (from d to d+N−n, where N and n are population and sample size) to remove unknown D. This only increases the tail at the true D. The calculation does not need IID question difficulties, independent model outcomes, or a model for unseen items. It does require a uniform sample without replacement from this fixed archive, a fixed size/roster, and no selective reporting or optional stopping.

Holm at 0.05 across 12 directed pair tests controls any false comparison. On the event no declared order is false, counting proven predecessors/successors gives simultaneous rank ranges. This covers ranks in this archived score table under repeated uniform draws, not the original paper's ranking procedure, future tasks, or a model provider's overall ability. No new model runs were used.

## Reproduce

From the repository root, enter the companion directory and fetch the original public data. The committed draw IDs reproduce exactly one documented draw. This release does not mirror the underlying model scores or question text.

```sh
cd rank-intervals
mkdir -p /tmp/veritas-arc
curl -fsSL https://raw.githubusercontent.com/DoriaXiao/anchor-dif/4686b957a85948b54b88ea8c86611984e48d9801/data/constat/arc_normal.csv -o /tmp/veritas-arc/arc_normal.csv
printf '%s  %s\n' f5c476d1c6eaea7b86acdb429c1fd63d4c2b28e994f645dc7339719c88d1f21e /tmp/veritas-arc/arc_normal.csv | sha256sum -c -
(cd arc && sha256sum -c LOCK.sha256)
python3 arc/prepare.py /tmp/veritas-arc/arc_normal.csv arc/draw-ids.txt /tmp/veritas-arc/full.csv /tmp/veritas-arc/sample.csv
python3 arc/verify_finite.py
python3 arc/finite.py /tmp/veritas-arc/sample.csv --population-size 1000 --confirm-uniform-sample | cmp - arc/arc-result.json
python3 arc/census.py arc/arc-result.json /tmp/veritas-arc/full.csv | cmp - arc/census.txt
```

If GitHub's raw service is unavailable, obtain the same path through Git at the pinned commit; the digest above stays the same.

Independent test: all uniform draws in 830 small null population/sample configurations verified exact p-value validity. Project direction: Trent; implementation and proofs were AI-assisted. This is a practical adaptation, not a novelty claim.
