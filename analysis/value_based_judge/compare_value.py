"""Does our checklist agree with the VALUE rubric? (convergent validity)

For each pretest scored by both judges: the student's average checklist score
(four answers) against their VALUE ratings. Spearman correlation, since both
are ordinal scales.

    python -m analysis.value_based_judge.compare_value --model gpt-6.1-sol
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from analysis.study_data import load_study  # noqa: E402
from analysis.value_based_judge.value_judge import DIMENSIONS  # noqa: E402

DATA = ROOT / "analysis" / "data"
PAIRS = {  # VALUE dimension -> the checklist questions closest to it
    "evidence": ["evidence_reasoning"],
    "position": ["recommendation", "counterargument"],
    "conclusions": ["recommendation", "counterargument", "uncertainty_revision"],
}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="gpt-6.1-sol")
    args = p.parse_args()

    check = pd.read_csv(DATA / "judge_checklist_scores.csv")
    check = check[(check["model"] == args.model) & (check["run"] == 1)]
    check = check[check["rubric_version"] == check["rubric_version"].iloc[-1]]
    value = pd.read_csv(DATA / "value_scores.csv")
    value = value[(value["model"] == args.model) & (value["run"] == 1)].set_index("attempt_id")

    answers = load_study(DATA).answers.set_index("id")["assessment_attempt_id"]
    check["attempt_id"] = check["answer_id"].map(answers)
    per_q = check.pivot_table(index="attempt_id", columns="construct", values="score")
    per_q = per_q.dropna(thresh=3)  # at least three of four answers scored (blank = missing)
    per_q["checklist_mean"] = per_q.mean(axis=1)

    both = per_q.join(value, how="inner")
    if both.empty:
        raise SystemExit("No tests scored by both judges yet. Run judge.py --attempts N and value_judge.py --attempts N.")
    print(f"Tests scored by both judges: {len(both)} (rubric {check['rubric_version'].iloc[0]}, model {args.model})\n")

    print("VALUE levels used (0-4):")
    for d in DIMENSIONS:
        print(f"  {d:22s}", both[d].value_counts().sort_index().to_dict())

    def rho(a, b):
        return round(both[a].corr(both[b], method="spearman"), 2)

    both["value_mean"] = both[list(DIMENSIONS)].mean(axis=1)
    print(f"\nOverall: checklist mean vs VALUE mean   Spearman rho = {rho('checklist_mean', 'value_mean')}")
    print("\nMatched pairs:")
    for d, qs in PAIRS.items():
        both[f"_{d}"] = both[qs].mean(axis=1)
        print(f"  VALUE {d:12s} vs checklist {' + '.join(qs):55s} rho = {rho(f'_{d}', d)}")
    print("\nEach VALUE dimension vs checklist mean:")
    for d in DIMENSIONS:
        print(f"  {d:22s} rho = {rho('checklist_mean', d)}")
    print("\nRough guide: rho 0.5 or more = strong agreement; 0.3-0.5 = moderate; under 0.3 = weak.")


if __name__ == "__main__":
    main()
