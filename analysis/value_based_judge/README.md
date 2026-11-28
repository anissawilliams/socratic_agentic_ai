# VALUE-based judge (comparison only)

Scores whole pretests with the AAC&U Critical Thinking VALUE rubric so we can
check that our checklist rubric (`analysis/judge/`) agrees with an established
definition of critical thinking (convergent validity). It is **not** the
study's scorer and is never used for posttests.

Both judges score the same whole tests (fixed selection, same seed):

    python -m analysis.judge.judge --stage pretest --model gpt-6.1-sol --attempts 40 --temperature -1
    python -m analysis.value_based_judge.value_judge --model gpt-6.1-sol --attempts 40 --temperature -1
    python -m analysis.value_based_judge.compare_value --model gpt-6.1-sol

- VALUE reads all four answers of a test together and rates five dimensions,
  0-4 (0 = below benchmark), with a quote for each rating.
- Blind to condition, class, student and stage, like the checklist judge.
- Output: `analysis/data/value_scores.csv` (resumable; private study data).
- The comparison reports Spearman correlations: overall, and for the VALUE
  dimensions closest to each checklist question.

VALUE rubric (c) AAC&U, licensed CC BY-NC-SA 4.0. Level descriptions are
quoted for non-commercial research use with attribution.
