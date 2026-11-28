"""Score whole pretests with the AAC&U Critical Thinking VALUE rubric.

A comparison measure, not the study's scorer: it lets us check that our
checklist agrees with an established definition of critical thinking
(convergent validity). VALUE scores a whole piece of work, so the judge reads
all four answers of one test together and rates the five VALUE dimensions
(0-4; 0 = below benchmark). Blind to condition, class and student, like the
checklist judge, and scores the same tests as `judge.py --attempts N`.

    python -m analysis.judge.judge --stage pretest --model gpt-6.1-sol --attempts 40 --temperature -1
    python -m analysis.value_based_judge.value_judge --model gpt-6.1-sol --attempts 40 --temperature -1
    python -m analysis.value_based_judge.compare_value --model gpt-6.1-sol

VALUE rubric (c) AAC&U, CC BY-NC-SA 4.0; level descriptions quoted from the
Critical Thinking VALUE Rubric for this non-commercial research use.
Output (resumable): analysis/data/value_scores.csv
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone

import pandas as pd

from analysis.judge.judge import (DEFAULT_CONTENT, DEFAULT_DATA, build_items, load_rubric,
                                  make_client, pick_attempts, sha)

ORDER = ["recommendation", "evidence_reasoning", "counterargument", "uncertainty_revision"]

DIMENSIONS = {
    "explanation_of_issues": ("Explanation of issues", {
        4: "Issue/problem to be considered critically is stated clearly and described comprehensively, delivering all relevant information necessary for full understanding.",
        3: "Issue/problem to be considered critically is stated, described, and clarified so that understanding is not seriously impeded by omissions.",
        2: "Issue/problem to be considered critically is stated but description leaves some terms undefined, ambiguities unexplored, boundaries undetermined, and/or backgrounds unknown.",
        1: "Issue/problem to be considered critically is stated without clarification or description."}),
    "evidence": ("Evidence: selecting and using information to investigate a point of view or conclusion", {
        4: "Information is taken from source(s) with enough interpretation/evaluation to develop a comprehensive analysis or synthesis. Viewpoints of experts are questioned thoroughly.",
        3: "Information is taken from source(s) with enough interpretation/evaluation to develop a coherent analysis or synthesis. Viewpoints of experts are subject to questioning.",
        2: "Information is taken from source(s) with some interpretation/evaluation, but not enough to develop a coherent analysis or synthesis. Viewpoints of experts are taken as mostly fact, with little questioning.",
        1: "Information is taken from source(s) without any interpretation/evaluation. Viewpoints of experts are taken as fact, without question."}),
    "context_assumptions": ("Influence of context and assumptions", {
        4: "Thoroughly (systematically and methodically) analyzes own and others' assumptions and carefully evaluates the relevance of contexts when presenting a position.",
        3: "Identifies own and others' assumptions and several relevant contexts when presenting a position.",
        2: "Questions some assumptions. Identifies several relevant contexts when presenting a position. May be more aware of others' assumptions than one's own (or vice versa).",
        1: "Shows an emerging awareness of present assumptions (sometimes labels assertions as assumptions). Begins to identify some contexts when presenting a position."}),
    "position": ("Student's position (perspective, thesis/hypothesis)", {
        4: "Specific position is imaginative, taking into account the complexities of an issue. Limits of position are acknowledged. Others' points of view are synthesized within position.",
        3: "Specific position takes into account the complexities of an issue. Others' points of view are acknowledged within position.",
        2: "Specific position acknowledges different sides of an issue.",
        1: "Specific position is stated but is simplistic and obvious."}),
    "conclusions": ("Conclusions and related outcomes (implications and consequences)", {
        4: "Conclusions and related outcomes (consequences and implications) are logical and reflect student's informed evaluation and ability to place evidence and perspectives discussed in priority order.",
        3: "Conclusion is logically tied to a range of information, including opposing viewpoints; related outcomes (consequences and implications) are identified clearly.",
        2: "Conclusion is logically tied to information (because information is chosen to fit the desired conclusion); some related outcomes (consequences and implications) are identified clearly.",
        1: "Conclusion is inconsistently tied to some of the information discussed; related outcomes (consequences and implications) are oversimplified."}),
}

SYSTEM = """You are rating a student's short written analysis of a decision scenario with the AAC&U
Critical Thinking VALUE rubric. Rate each of the five dimensions from 0 to 4 using the level
descriptions. Assign 0 when the work does not meet level 1. The student answered four questions
under time pressure; judge the answers together as one piece of work.

Rules:
- Judge only the reasoning. Ignore length, spelling, grammar and fluency in English.
- Do not reward or penalize the decision the student reached.
- The problem was given to the student in the scenario; for "explanation of issues", judge how
  clearly the student's own answers state and frame the issue.
- When unsure between two levels, choose the lower one.
Return JSON only, with a short quote from the work supporting each rating."""

USER = """SCENARIO
{scenario}

STUDENT'S WORK
{work}

VALUE DIMENSIONS AND LEVELS
{dims}
"""


def schema() -> dict:
    entry = {"type": "object", "additionalProperties": False,
             "properties": {"level": {"type": "integer", "enum": [0, 1, 2, 3, 4]},
                            "quote": {"type": "string"}, "rationale": {"type": "string"}},
             "required": ["level", "quote", "rationale"]}
    return {"name": "value_rating", "strict": True,
            "schema": {"type": "object", "additionalProperties": False,
                       "properties": {k: entry for k in DIMENSIONS}, "required": list(DIMENSIONS)}}


def dims_text() -> str:
    out = []
    for key, (title, levels) in DIMENSIONS.items():
        out.append(f"{key}: {title}\n" + "\n".join(f"  {lvl}: {levels[lvl]}" for lvl in (4, 3, 2, 1)))
    return "\n\n".join(out)


def tests(args) -> list[dict]:
    rubric, _ = load_rubric()
    items = build_items(args.data, args.content, "pretest", rubric)
    keep = pick_attempts(items, args.attempts)
    out = []
    for aid in keep:
        part = items[items["attempt_id"] == aid].set_index("construct")
        work = "\n\n".join(
            f"Q{i + 1}. {rubric['constructs'][c]['question']}\n\"\"\"{part.loc[c, 'answer'].strip() if c in part.index else ''}\"\"\""
            for i, c in enumerate(ORDER))
        out.append({"attempt_id": aid, "scenario": part["scenario"].iloc[0].strip(), "work": work})
    return out


FIELDS = ["attempt_id", "run", *DIMENSIONS, "total", "detail_json", "model", "prompt_sha256", "scored_at"]


def main(argv=None, client=None) -> None:
    p = argparse.ArgumentParser(description="Score whole pretests with the VALUE rubric.")
    p.add_argument("--model", required=True)
    p.add_argument("--attempts", type=int, default=40)
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--temperature", type=float, default=0.0, help="-1 for models that reject it")
    p.add_argument("--data", default=DEFAULT_DATA, type=lambda s: __import__("pathlib").Path(s))
    p.add_argument("--content", default=DEFAULT_CONTENT, type=lambda s: __import__("pathlib").Path(s))
    args = p.parse_args(argv)
    temperature = None if args.temperature < 0 else args.temperature
    prompt_sha = sha(SYSTEM + USER + dims_text() + json.dumps(schema(), sort_keys=True))

    out = args.data / "value_scores.csv"
    done = set()
    if out.exists():
        prev = pd.read_csv(out, dtype=str)
        prev = prev[(prev["model"] == args.model) & (prev["prompt_sha256"] == prompt_sha)]
        done = set(zip(prev["attempt_id"], prev["run"].astype(int)))
    todo = [(t, r) for r in range(1, args.repeats + 1) for t in tests(args) if (t["attempt_id"], r) not in done]
    print(f"VALUE: {args.attempts} tests x {args.repeats} runs; {len(todo)} to score (model {args.model})")

    client = client or make_client()
    new_file = not out.exists()
    with out.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for n, (t, r) in enumerate(todo, start=1):
            kwargs = {"model": args.model, "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": USER.format(scenario=t["scenario"], work=t["work"], dims=dims_text())}],
                "response_format": {"type": "json_schema", "json_schema": schema()}}
            if temperature is not None:
                kwargs["temperature"] = temperature
            reply = json.loads(client.chat.completions.create(**kwargs).choices[0].message.content)
            levels = {k: int(reply[k]["level"]) for k in DIMENSIONS}
            writer.writerow({"attempt_id": t["attempt_id"], "run": r, **levels, "total": sum(levels.values()),
                             "detail_json": json.dumps(reply, ensure_ascii=False), "model": args.model,
                             "prompt_sha256": prompt_sha, "scored_at": datetime.now(timezone.utc).isoformat()})
            handle.flush()
            if n % 10 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)}")
    print(f"Scores: {out}")


if __name__ == "__main__":
    main()
