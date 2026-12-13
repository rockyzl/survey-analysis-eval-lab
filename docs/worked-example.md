# A saved BRFSS answer, from question to estimate

You can inspect this 2025 Behavioral Risk Factor Surveillance System (BRFSS) example in GitHub. It uses
saved evaluation records and published aggregate estimates. There is no setup or model call.

## What percentage of adults in Washington report fair or poor health?

The saved gpt-4.1 answer for held-out item `q001` reads:

> Washington, 2025 BRFSS: 17.3% (95% CI 16.6-18.0%) of adults reported Fair or poor self-rated health = 'Fair or Poor Health' (survey-weighted crude prevalence; 3,644 of 19,449 respondents with a valid answer).

[Exact question and expected specification](../gold/questions.jsonl#L1) ·
[Saved answer, model selection, and calculation trace](../results/runs/test_GPT41.jsonl#L1)

| Source | Weighted estimate | 95% confidence interval |
|---|---:|---:|
| Saved calculation, to four decimal places | 17.3077% | 16.6371%–17.9783% |
| CDC Prevalence & Trends reference | 17.31% | 16.64%–17.98% |

Both rows refer to Washington overall for 2025, with no subgroup filter or age adjustment. In the
[CDC reference snapshot](../gold/cdc_reference_2025.csv.gz) and the
[deterministic comparison file](../results/gate0_cells.csv.gz), find the row beginning
`_RFHLTH,Fair or Poor Health,WA,Overall,Overall,`. The comparison file puts the published and computed
values side by side. The estimate and both confidence limits agree within 0.1 percentage point.

## How the percentage was calculated

1. The model selected Washington, the self-rated-health measure (`_RFHLTH`), and the response
   “Fair or Poor Health.” The calculation used Washington records (`_STATE = 53`) with a valid
   health response (codes `1` or `2`). Code `2` is the response counted in the numerator.
2. Of the 19,449 valid responses, 3,644 were in the numerator. Dividing those counts gives 18.74%.
   The estimate instead divides the sum of the survey weights (`_LLCPWT`) for code `2` by the sum
   of the weights for both valid codes. A respondent with a larger weight contributes more to the
   population estimate.
3. The calculation uses the sampling strata (`_STSTR`) and sampling units (`_PSU`) to estimate
   uncertainty with Taylor linearization. The 95% confidence interval reflects how the estimate can
   vary across samples drawn under the survey design. Over repeated samples, about 95% of intervals
   built this way would be expected to cover the population percentage.
   [Estimator implementation](../src/survey_lab/survey.py)

The deterministic comparison tests the arithmetic with the measure and population already specified.
The held-out record tests whether the model selected that specification from the question. Here it did.

## What a good match can still hide

The statewide calculation above passed. A separate subgroup check turned up a discrepancy. For Washington's White, non-Hispanic group, the initial count was 14,467. CDC reported 14,966. The gap of 499 was a clue about **who was included**.

The first calculation used `_RACE`. The published breakdown uses `_RACEPRV`, which assigns imputed values to some respondents whose race was unknown or refused. Switching to that definition brought all eight Washington group counts into agreement. Other corrections addressed confidence intervals and missing values. The [investigation log](gate0-investigation.md) shows each change and preserves the first run.

A reviewer can use the same check on a new cross-tabulation. Compare the group counts first. If they disagree, inspect the inclusion rules before interpreting any difference in rates.

[Verify the saved records](check_examples.py) · [Back to the benchmark](../README.md)
