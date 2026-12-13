"""Check the README examples with Python's standard library and saved records."""
import csv
import gzip
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"


def records(policy):
    with (RESULTS / "runs" / f"test_{policy}.jsonl").open(encoding="utf-8") as stream:
        return {item["id"]: item for item in map(json.loads, stream)}


def main():
    wa = records("GPT41")["q001"]
    raw = 100 * wa["n_yes"] / wa["n_denom"]
    with gzip.open(RESULTS / "gate0_cells.csv.gz", "rt", encoding="utf-8") as stream:
        row, = (r for r in csv.DictReader(stream)
                if (r["questionid"], r["response"], r["locationabbr"],
                    r["break_out_category"], r["break_out"])
                == ("_RFHLTH", "Fair or Poor Health", "WA", "Overall", "Overall"))
    for key, field in [("estimate", "data_value"), ("ci_low", "confidence_limit_low"),
                       ("ci_high", "confidence_limit_high")]:
        assert round(wa[key], 2) == float(row[field])
    print(f"Washington: raw {raw:.2f}%, weighted {wa['estimate']:.2f}%, "
          f"95% CI {wa['ci_low']:.2f}% to {wa['ci_high']:.2f}%")
    summary = json.loads((RESULTS / "gate0_summary.json").read_text())
    groups = [summary[k] for k in ("G0_primary", "G0_breakout")]
    assert all(g["reproduced"] == g["cells_compared"] for g in groups)
    total = sum(g["reproduced"] for g in groups)
    assert total == 165794
    print(f"After corrections: {total:,} matched jurisdiction-level cells, excluding medians.")
    ai, reference = records("ROUTER"), records("EXPERT")
    assert ai.keys() == reference.keys() and len(ai) == 166
    assert all(r["score"]["correct"] for r in reference.values())
    misses = {key for key, item in ai.items() if not item["score"]["correct"]}
    decision = json.loads((RESULTS / "noninferiority.json").read_text())
    comparison = decision["comparisons"]["ROUTER"]
    assert misses == set(comparison["policy_errors"]) and len(misses) == 8
    assert comparison["ci_low"] * 100 < -decision["margin_pp"]
    assert comparison["non_inferior"] is False
    print(f"AI workflow: {len(ai)-len(misses)}/{len(ai)} correct. Review {sorted(misses)}")


if __name__ == "__main__":
    main()
