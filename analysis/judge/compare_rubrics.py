"""Compare the checklist scores (1-5) with the earlier 0-3 scores on the same answers.

    python -m analysis.judge.compare_rubrics

Shows, for answers scored by both: how spread out each scale is, how often
two runs of the same judge agree, and which criteria are met most and least.
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "analysis" / "data"


def run_agreement(df: pd.DataFrame) -> dict:
    wide = df.pivot_table(index="answer_id", columns="run", values="score", aggfunc="first").dropna()
    if 1 not in wide or 2 not in wide:
        return {"answers": len(wide)}
    a, b = wide[1].astype(float), wide[2].astype(float)
    out = {"answers": len(wide), "same_score_%": float(round((a == b).mean() * 100, 1)),
           "within_1_%": float(round(((a - b).abs() <= 1).mean() * 100, 1))}
    try:
        from sklearn.metrics import cohen_kappa_score
        out["weighted_kappa"] = float(round(cohen_kappa_score(a.astype(int), b.astype(int), weights="quadratic"), 2))
    except Exception:
        pass
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--model", help="only this judge model (default: the most recent one)")
    p.add_argument("--versus", help="second model to compare on the same answers")
    args = p.parse_args()

    allv = pd.read_csv(DATA / "judge_checklist_scores.csv")
    model = args.model or allv["model"].iloc[-1]
    allv_m = allv[allv["model"] == model]
    new = allv_m[allv_m["rubric_version"] == allv_m["rubric_version"].iloc[-1]]
    if args.versus:
        return compare_models(allv, new, model, args.versus)
    print(f"Judge model: {model}")
    earlier = set(allv_m.loc[allv_m["rubric_version"] != new["rubric_version"].iloc[0], "answer_id"])
    fresh = new[~new["answer_id"].isin(earlier)]
    old_path = DATA / "judge_scores.csv"
    old = pd.read_csv(old_path) if old_path.exists() else pd.DataFrame()
    if not old.empty:
        old = old[old["rubric_version"] == old["rubric_version"].max()]
        old = old[old["answer_id"].isin(new["answer_id"])]

    print(f"Checklist rubric {new['rubric_version'].iloc[0]}: {new['answer_id'].nunique()} answers\n")
    print("Score spread (all runs)")
    print("  checklist 1-5:", new["score"].value_counts().sort_index().to_dict(),
          f"| missing: {int(new['score'].isna().sum())}")
    if not old.empty:
        print(f"  old 0-3 (v{old['rubric_version'].iloc[0]}):", old["score"].value_counts().sort_index().to_dict())

    print("\nRun-to-run agreement")
    print("  checklist:", run_agreement(new))
    if not old.empty:
        print("  old 0-3:  ", run_agreement(old))

    print("\nHow often each criterion is met (all runs)")
    rows = []
    for _, r in new.dropna(subset=["score"]).iterrows():
        for cid, v in json.loads(r["criteria_json"]).items():
            rows.append({"construct": r["construct"], "criterion": cid, "met": bool(v.get("met"))})
    if rows:
        met = pd.DataFrame(rows).groupby(["construct", "criterion"], sort=False)["met"].mean().mul(100).round(0)
        print(met.to_string())

    if earlier and not fresh.empty:
        print(f"\nHold-out check: {fresh['answer_id'].nunique()} answers never used to tune the rubric")
        print("  spread:", fresh["score"].value_counts().sort_index().to_dict())
        print("  agreement:", run_agreement(fresh))
        print("  mean by question:", fresh.groupby("construct")["score"].mean().round(2).to_dict())

    print("\nBy question (mean score, checklist)")
    print(new.groupby("construct")["score"].agg(["count", "mean", "std"]).round(2).to_string())


def compare_models(allv: pd.DataFrame, a: pd.DataFrame, model_a: str, model_b: str) -> None:
    """Two judge models, same rubric version, same answers: how often they agree."""
    version = a["rubric_version"].iloc[0]
    b = allv[(allv["model"] == model_b) & (allv["rubric_version"] == version)]
    if b.empty:
        raise SystemExit(f"No scores from {model_b} with rubric {version}.")
    sa = a[a["run"] == 1].set_index("answer_id")
    sb = b[b["run"] == 1].set_index("answer_id")
    both = sa.index.intersection(sb.index)
    x, y = sa.loc[both, "score"].astype(float), sb.loc[both, "score"].astype(float)
    print(f"Rubric {version}: {model_a} vs {model_b} on {len(both)} answers (run 1 of each)\n")
    print("Score spread")
    print(f"  {model_a}:", x.value_counts().sort_index().to_dict(), "mean", round(x.mean(), 2))
    print(f"  {model_b}:", y.value_counts().sort_index().to_dict(), "mean", round(y.mean(), 2))
    print("\nAgreement between the two models")
    print(f"  same score: {float(round((x == y).mean() * 100, 1))}%   within 1: {float(round(((x - y).abs() <= 1).mean() * 100, 1))}%")
    print(f"  {model_b} higher on {int((y > x).sum())} answers, lower on {int((y < x).sum())}")
    print("\nRun-to-run agreement within each model")
    print(f"  {model_a}:", run_agreement(a))
    print(f"  {model_b}:", run_agreement(b))
    diff = (y - x).abs().sort_values(ascending=False)
    print("\nLargest disagreements (answer_id, scores) to read first:")
    for aid in diff.index[:8]:
        if diff[aid] == 0:
            break
        print(f"  {aid}: {model_a} {int(x[aid])}, {model_b} {int(y[aid])}")


if __name__ == "__main__":
    sys.exit(main())