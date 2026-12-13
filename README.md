# CDC BRFSS Survey Analysis & Evaluation Lab

**Which number should go in a Washington health report, 18.74% or 17.31%?** Both come from the same survey. The first describes the people who answered. The second estimates the share of adults in the state who reported fair or poor health. For a statewide report, use **17.31%**.

![Of 19,449 respondents, 3,644 reported fair or poor health. Weighting gives 17.31%, matching CDC, with a 95% interval of 16.64% to 17.98%.](docs/washington-estimate.png)

[Follow the calculation](docs/worked-example.md) · [See the saved answer](results/runs/test_GPT41.jsonl#L1) · [Check the data sources](data/manifest.json)

## What can a survey analyst automate?

I tested two decisions separately using the CDC's 2025 Behavioral Risk Factor Surveillance System (BRFSS). One is how to calculate an estimate. The other is how to translate someone's question into the right analysis.

**1. Reuse the calculation once the definitions match.** The first run matched only 90.2% of published subgroup results. In one Washington group, the code counted 14,467 respondents and CDC counted 14,966. Tracking down the missing 499 exposed a difference in how the two tables assigned respondents to groups.

After aligning group definitions and confidence interval rules, the code reproduced **165,794 of 165,794** overall and subgroup results across jurisdictions. Each estimate and both confidence limits matched within 0.1 percentage point. A separate check of median rows matched 318 of 320.

[First run](results/gate0_v1_prespecified/gate0_summary.json) · [What changed](docs/gate0-investigation.md) · [Corrected run](results/gate0_summary.json)

**2. Keep a reviewer for the question.** The automated workflow answered or correctly declined 158 of 166 held-out questions. A reference program given the intended analysis for each question scored 166 of 166. The study could not rule out a loss larger than the 7.5 percentage points allowed in advance.

![The workflow scored 95.2%. The estimated difference from the reference was −4.8 points. Its 95% interval from −9.2 to −1.6 crosses the −7.5 point limit.](docs/review-decision.png)

Before using a number, check the outcome, population and subgroup the workflow selected. The benchmark uses AI-authored questions and expected answers. It measures performance on that test set. It has no field deployment or user study.

[Held-out scores](results/test_summary.json) · [Decision record](results/noninferiority.json) · [Study protocol](docs/protocol.md) · [All results](results/tables.md)

**Verify the examples** with `python docs/check_examples.py` from the repository root. The [check](docs/check_examples.py) reads saved results with Python's standard library. No API key or new model run is needed. You can also [run the pipeline](#running-it) or [review engineering checks](docs/ai-assisted-engineering.md).

## How it works

```
question ─► TEMPLATE matcher (regex, no LLM) ── confident? ──► spec
         └► else LLM (gpt-4o / gpt-4.1) ─► JSON spec only
spec ─► guard (catalog allow-list; unknown keys, variables, years, geographies, statistics rejected)
     ─► deterministic executor (weights _LLCPWT, strata _STSTR, PSU _PSU; Taylor linearization)
     ─► deterministic answer text ─► grounding check (every number in the text must come from the executor)
```

- **The LLM selects the analysis.** It picks a measure, a response category, a geography and at most one subgroup,
  or it abstains with a reason code. The executor computes the estimate and interval. Every scored answer in the
  final evaluation passed the numeric grounding check, including the 791 that involved an LLM call.
- **Each answer shows its trace.** The trace lists the variable, the numerator and denominator codes, the
  denominator rule, the subgroup filter, the weight and design variables, and the variance method.
- **National summaries** use CDC's convention of reporting a median of jurisdiction estimates. Pooled
  national prevalence is outside the supported scope.
- **Catalog.**
  - The [codebook](catalog/codebook.json) is parsed from the CDC codebook, with administrative variables dropped.
  - The [indicator catalog](catalog/indicators.json) maps 55 CDC Prevalence & Trends questions to survey variables and codes,
    plus 5 break-out categories.

## Prespecified protocol and addenda

The [written protocol](docs/protocol.md) and [machine-readable protocol](protocol.json) were committed
(`570cead`) before Gate 0 and before any LLM call.

| Addendum | What it records |
|---|---|
| A1 | Gate 0 convention fixes |
| A2 | Dev-phase prompt and matcher changes, frozen at `74b3e9a` |
| A3 | Live calls stopped mid held-out run; Azure OpenAI results marked provisional, later superseded |
| A4 | Provider switched to the OpenAI API with pinned model snapshots, written before any OpenAI call |
| A5 | First OpenAI attempt blocked by zero credits |
| A6 | A4 executed once credits were added: held-out and stress runs, primary decision recorded |

**Commit hashes.** Before publication, the history was rewritten to remove local file-system paths from logs (and
to rephrase some wording). Hashes recorded in `results/*.json`, `results/tables.md` and protocol addenda A2–A6 refer to the
pre-rewrite history. Mapping: `ee64945` → `d07db7e`, `cd68f2b` → `74b3e9a`, `c6e13c6` → `56c889a`, `570cead` →
`570cead`. Commit order and dates are unchanged. See the [full commit map](docs/commit-map.md).

The held-out and stress runs below ran once, at commit `56c889a` (`code_dirty: false`), on the OpenAI API:

| Model | Snapshot |
|---|---|
| gpt-4o | `gpt-4o-2024-11-20` |
| gpt-4.1 | `gpt-4.1-2025-04-14` |
| gpt-4.1-mini (exploratory arm only) | `gpt-4.1-mini-2025-04-14` |

Every logged call records the snapshot the API returned. Earlier provisional Azure results are superseded and
kept in the [provisional results directory](results/azure_provisional/).

## Results

The [generated results tables](results/tables.md) are built by [`scripts/make_tables.py`](scripts/make_tables.py).

### Gate 0: deterministic code vs CDC published values

Tolerance is |Δ| ≤ 0.1 pp on the point estimate and on both CI limits. Numbers come from
the [final summary](results/gate0_summary.json) and [first-run summary](results/gate0_v1_prespecified/gate0_summary.json).

| Cell set | Run 1 (prespecified conventions) | Run 2 (after addendum A1) |
|---|---|---|
| Overall: 55 questions × all responses × 50 jurisdictions | 97.7% (7,715 / 7,897) | **100.0% (7,897 / 7,897)** |
| Break-outs (sex, age, race/ethnicity, education, income) | 90.2% (142,384 / 157,897), **failed the 95% bar** | **100.0% (157,897 / 157,897)** |
| CDC US / UW median rows (point only) | 96.9% (310 / 320) | **99.4% (318 / 320)** |

- **Run 2 precision.** The maximum point difference was 0.005 pp, which is CDC's 2-decimal rounding. The maximum
  CI difference was 0.0194 pp. CDC's numerator `sample_size` matched exactly in 100% of the overall and subgroup cells compared.
- **What run 1 exposed.** The [failure investigation](docs/gate0-investigation.md) documents four CDC conventions.

  1. race comes from `_RACEPRV`, not `_RACE`;
  2. CIs are truncated to [0, 100];
  3. records missing the break-out variable are **dropped before** domain estimation, which changes the
     per-stratum PSU counts and hence the variance;
  4. the medians include suppressed jurisdictions.
- **Still unexplained (not tuned away).** Two NHPI median cells, and 135 of about 215k suppression decisions at
  the RSE ≈ 0.3 boundary.

### Held-out test split: 166 items (119 answerable, 47 should-abstain), run once

For an answerable item, the main score checks whether the point estimate is within 0.1 percentage point of
the published reference. The analysis specification is scored separately, and the confidence limits were
checked in Gate 0. For an out-of-scope item, any abstention counts as correct. See the
[scoring code](src/survey_lab/evaluate.py), [primary test summary](results/test_summary.json) and
[exploratory test summary](results/test_exploratory_summary.json).

| Policy | Outcome correct [95% CI] | Numeric agreement (answerable) | Abstain P / R | Cost total (per q) | Latency p50 / p95 | LLM calls | Cached / prompt tokens |
|---|---|---|---|---|---|---|---|
| EXPERT (gold spec → executor) | 100.0% [97.7, 100] | 100.0% | 1.00 / 1.00 | $0 | 0.06 / 0.12 s | 0 | n/a |
| TEMPLATE (no LLM) | 62.0% [54.5, 69.1] | 49.6% | 0.42 / 0.94 | $0 | <0.01 s | 0 | n/a |
| GPT4O | 95.8% [91.6, 97.9] | 95.0% | 0.88 / 0.98 | $0.895 ($0.0054) | 0.94 / 1.19 s | 166 | 459,264 / 520,134 |
| GPT41 | **97.6% [94.0, 99.1]** | 98.3% | 0.96 / 0.96 | $0.515 ($0.0031) | 0.85 / 1.10 s | 166 | 438,656 / 520,134 |
| **ROUTER** (primary; template → 4o → 4.1) | 95.2% [90.8, 97.5] | 95.8% | 0.90 / 0.94 | $0.563 ($0.0034) | 0.85 / 1.10 s | 104 | 285,568 / 325,921 |
| ROUTER_T41 (exploratory, A2; template → 4.1) | 97.0% [93.1, 98.7] | 99.2% | 0.98 / 0.91 | $0.325 ($0.0020) | 0.79 / 1.06 s | 104 | 273,792 / 325,921 |
| ROUTER_MINI (**post-hoc exploratory**, A4; template → 4.1-mini → 4.1) | 94.0% [89.3, 96.7] | 97.5% | 0.95 / 0.85 | **$0.077 ($0.00046)** | 1.01 / 1.75 s | 108 | 300,288 / 338,454 |

- **TEMPLATE alone** answers 62 items, 59 correctly, and defers the rest. In TEMPLATE-only mode a deferral
  counts as an abstention, which is why its abstention precision is low.
- **ROUTER never escalated to gpt-4.1.** gpt-4o never reported `confidence: "low"` and never failed the guard.
  ROUTER_MINI escalated 4 of 104 items.
- **Prompt caching was measured from the API usage fields, not assumed.** 84–89% of prompt tokens on the held-out
  split and 83–94% on the stress set were reported as cached.
- **Latency** is per-call API latency logged at call time, plus local execution. Router arms reuse the logged
  latency of identical cached calls.

The primary router made 104 model calls versus 166 for gpt-4.1 alone. The list-price estimates for
those calls were $0.563 and $0.515, respectively, using the recorded cached-token counts.

#### Prespecified non-inferiority decision

The protocol requires the lower confidence limit for the paired difference to exceed −7.5 percentage
points. The [decision record](results/noninferiority.json) gives the exact values.

| Comparison (paired, Newcombe method 10) | Difference vs EXPERT | 95% CI | Margin −7.5 pp |
|---|---|---|---|
| **ROUTER vs EXPERT (primary)** | **−4.8 pp** | **[−9.2, −1.6]** | **not shown non-inferior** |
| GPT41 vs EXPERT (prespecified secondary) | −2.4 pp | [−6.0, +0.3] | non-inferior |
| GPT4O vs EXPERT (exploratory) | −4.2 pp | [−8.5, −1.1] | not shown |
| ROUTER_T41 vs EXPERT (exploratory) | −3.0 pp | [−6.9, −0.2] | meets margin (exploratory, not a decision) |
| ROUTER_MINI vs EXPERT (post-hoc exploratory) | −6.0 pp | [−10.7, −2.5] | not shown |

- **The decision.** The prespecified primary result is a **fail**. The router made 8 errors, and EXPERT was
  correct on every one of them.
- **Post-hoc sensitivity, not part of the decision.** Item q101 ("flu vaccination among women 65+") was relabeled
  as answerable, because 65+ is the flu-shot indicator's own universe and so only one subgroup is involved. With
  that relabel:
  - ROUTER moves to −4.2 pp [−8.5, −1.1], still not shown non-inferior;
  - GPT41 moves to −1.8 pp [−5.2, +0.8].

### Stress set: 39 items written after the first held-out results, reported separately

See the [stress summary](results/stress_summary.json) and [exploratory stress summary](results/stress_exploratory_summary.json).

| Policy | Outcome correct [95% CI] | Abstain P / R | Cost |
|---|---|---|---|
| EXPERT | 100% [91.0, 100] | 1.00 / 1.00 | $0 |
| TEMPLATE | 53.8% [38.6, 68.4] | 0.52 / 0.75 | $0 |
| GPT4O | 89.7% [76.4, 95.9] | 0.83 / 0.94 | $0.202 |
| GPT41 | 92.3% [79.7, 97.3] | 0.93 / 0.88 | $0.117 |
| ROUTER | 71.8% [56.2, 83.5] | 0.79 / 0.69 | $0.119 |
| ROUTER_T41 | 74.4% [58.9, 85.4] | 0.91 / 0.63 | $0.065 |
| ROUTER_MINI (post-hoc) | 76.9% [61.7, 87.4] | 1.00 / 0.63 | $0.020 |

On adversarial wording, the template front end is the weakest link. When it is confidently wrong, the router
inherits the error.

## Failure modes observed

- **Template: unknown restriction words are dropped silently.**
  - "Among veterans in Virginia, what percent smoke?" answered VETERAN3 = Yes.
  - "Among caregivers in Iowa…" answered for all adults.
  - In the stress set, "ladies" and "Latino" were not recognized.
  - Denominator shifts ("of adults who drink alcohol…"), compounds ("obese or overweight") and negation
    ("Virginia (not West Virginia)") were all answered wrongly.
  - A regex matcher can only defer on words it knows.
- **gpt-4o: over-abstention.** It answered `topic_not_in_catalog` for prediabetes, share aged 65+, pregnancy-only
  diabetes and self-employed. It answered `multiple_subgroups` for single income and education subgroups.
- **gpt-4.1: a few distinct failure types.**
  - It abstained `geography_unavailable` on "18–24 year olds in New York".
  - It treated "75+ flu shot" as two subgroups.
  - It answered "HIV prevalence in DC" with *HIV testing*, a semantic substitution that the guard cannot catch.
  - In the stress set it answered an explicit "pooled national, not median" request with the state median. The
    answer text does label it a median.
- **gpt-4.1-mini (post-hoc arm): misses multi-subgroup traps.** It answered "college-educated women", "Black
  men" and "women aged 18–24" with one subgroup dropped.
- **A debatable gold label.** q101 is discussed above. The gold label was not edited.

## Spend

Estimated spend for the logged OpenAI run was **$1.80** at list price, over 538 unique API calls.
See the [spend record](results/spend.json).

| Model | Calls | Spend |
|---|---|---|
| gpt-4o | 205 | $1.10 |
| gpt-4.1 | 205 | $0.63 |
| gpt-4.1-mini | 128 | $0.07 |

- **Cap.** The USD 8 cap was enforced in the client.
- **Prices.** The repo records the [OpenAI Standard-tier list prices](docs/pricing.json) retrieved on 2026-11-20.
- **Not counted.** The earlier provisional runs on an Azure OpenAI deployment (`results/azure_provisional/`) were
  superseded by the OpenAI API run and are not part of this total.

## Scope and limitations

- **The same author wrote everything that is scored.** The questions, the gold specs, the template matcher and the
  prompts were all written by the same AI agent. Prompts and matcher were tuned on dev only, but the author had
  seen the test wording. The sample is small: 166 held-out items and 39 stress items.
- **EXPERT is a reference pipeline.** It executes the expected specification for each item and returns its
  specified abstention where applicable. Gate 0 tests the calculations separately.
- **Dev was not re-run on the OpenAI provider.** The prompt was tuned on dev against the earlier Azure OpenAI
  deployments of gpt-4o and gpt-4.1, whose exact snapshots were not logged.
- **Crude prevalence only.** No age adjustment, means, counts, trends, multi-subgroup or sub-state estimates.
- **One survey year (2025).** California, Mississippi and Nevada contributed no 2025 data. National values follow
  CDC's jurisdiction-median convention. Pooled national estimates are outside scope.
- **Costs are list-price estimates** from logged tokens, not invoice amounts.
- **gpt-5.2 was dropped** (A4). All results describe this benchmark. Adoption, analyst time saved, and
  public-health outcomes were outside the evaluation.

## Running it

Follow the [data manifest](data/manifest.json) for download URLs, expected paths and SHA-256 hashes. Extract
the survey transport and codebook files to the paths used by `make data` in the [Makefile](Makefile).

```sh
uv sync
make data gate0 questions test
```

- **Offline model replay.** `make eval-offline` requires a matching local
  `results/llm_cache.jsonl` (gitignored). The command stops on a cache miss and makes no API calls.
  A fresh checkout can inspect the [saved run records](results/runs/) and [generated tables](results/tables.md).
- **Live calls** need `OPENAI_API_KEY` and `SURVEYLAB_LLM_ENABLED=1`.
- **Spend cap.** `SURVEYLAB_SPEND_CAP_USD` (default 8) stops live calls at the cap.
- **Azure.** `SURVEYLAB_LLM_PROVIDER=azure` exists only to replay the superseded Azure cache.
- **Tests:** `uv run pytest` runs 50 tests, covering:
  - variance vs a hand-computed example and `samplics`;
  - denominator and missing-code rules;
  - guard rejections;
  - grounding;
  - cost, snapshot pinning and the spend cap;
  - the Newcombe CI against the published example;
  - CDC regression cells.

## Provenance

- The [CDC reference snapshot](gold/cdc_reference_2025.csv.gz) contains aggregate rows from CDC Prevalence & Trends
  (`dttw-5yxu`).
- The [engineering note](docs/ai-assisted-engineering.md) records Lu Zhang's direction of the AI coding agent
  and the defects caught during verification. See [third-party attribution](THIRD_PARTY.md) for source materials.
