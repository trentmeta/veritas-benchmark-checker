# Paired rank intervals

A conservative, standard-library calculator for rank uncertainty with paired 0/1 answers. It turns the concern raised in [MathArena issue #52](https://github.com/eth-sri/matharena/issues/52) into a reusable check. It is not an official MathArena recalculation, a new statistical theorem, or an estimate of that benchmark's coverage.

## Run

```sh
python3 rank_ci.py synthetic.csv --assume-iid-items
python3 verify.py
python3 near_tie.py
python3 clustering_demo.py
```

Input: the first CSV column is `item` (unique question ID), followed by two or more model names. Each row is one sampled question with a paired binary score for every model. The script refuses blanks, nonbinary scores, and duplicate IDs. The roster, question sampling plan and decision to report should not be selected after looking at the outcomes. The explicit flag is an acknowledgement, not a test of the sampling assumptions. A fixed set of contest problems, multiple attempts at the same question, or multiple variants of one question cannot be assumed to be independent draws merely by assigning different IDs.

## What it proves, under its assumptions

A rank is 1 plus the number of models with strictly higher underlying accuracy. True ties can share a rank. We assume IID sampled item vectors with arbitrary dependence among models *within* each vector. In particular, the pairwise outcomes win, loss, tie are IID for each fixed pair. Conditional on the number of discordant questions, wins have a binomial parameter at most 1/2 under the null “model i's accuracy is no greater than model j's.” The exact upper binomial tail is therefore a valid one-sided p-value. This argument does not require independence across tests.

Use [Holm step-down](https://doi.org/10.2307/4615733) across every ordered comparison, not separately per model. The probability of any false strict ordering is at most alpha. On the event all orderings are true, their transitive closure is also true. If a model has B models proven above and W proven below, its rank lies in [1+B, m−W]. All intervals then cover simultaneously. These are sharp endpoints *given the inferred order alone*, not a claim of optimal statistical power. If the inferred relation is cyclic, the calculator reports all ranges as [1,m] rather than pretending the claims are compatible.

The ordered-comparison foundation is established; see [Mogstad, Romano, Shaikh and Wilhelm, §3.3](https://home.uchicago.edu/~amshaikh/webfiles/rankingsconf.pdf#page=17) and [Al Mohamad, Goeman and van Zwet](https://arxiv.org/abs/1812.05507). The contribution here is a reproducible binary benchmark implementation, audit fixtures, and explicit sample assumptions.

## Checks and examples

- Exhaustive enumeration compared closure-derived ranges to every compatible linear ordering over 32,768 six-model graphs. The test also checks ties, malformed scores, exact tails and threshold equality for Holm step-down.
- In a synthetic near tie at 51 models and 120 sampled questions, the unadjusted exact per-comparison rule covered the true top model's rank about **59.0%** of the time. A Bonferroni correction over the 50 incoming comparisons gave **98.0%** in that example. This separate one-rank illustration is not the tool's all-model Holm procedure, nor is it a real benchmark coverage estimate.
- In the synthetic duplication example, two equally good models trade wins fairly across 12 independent questions. Treating 20 copies of each as if independent gives a false strict ordering in about 77% of repetitions. Correction across comparisons cannot repair a broken sampling unit.
- A built-in check reports the minimum number of discordant questions required to pass the first Holm threshold even if all favor one model. For 51 models and alpha .05, that is **16**. This is a minimum for the first rejection, not a power calculation or required overlap for every later rejection.

Project direction: Trent. Dot assisted with implementation, proofs, and checking. Nothing here asserts that the underlying AI model scores are wrong. No automated outreach, paid inference, or downstream data redistribution.

## Real-data demonstration

See [the ARC example](arc/README.md) for finite-sample inference on a random draw from a fixed archived population, without assuming IID questions.
