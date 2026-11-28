# Study log

One running record of decisions, changes and incidents during data collection,
newest first. Each entry: date, what happened, why, and whether participants
were affected. Longer write-ups go in their own file in docs/ and are
linked from here.

No codes, student IDs or written answers in this log.

Items marked **(check)** were reconstructed afterwards; confirm the exact date
or value from the database, the codes files or git history.

---

## 2026-11-25 · Judge model chosen

- gpt-6.1-sol selected over gpt-6-sol (same cost). Rubric 1.2.0, 80 pretest answers x 2 runs.
- Run-to-run agreement: 6.1 88.6% vs 6-sol 83.5% same score. Between models: 77.5% same, 97.5% within 1; no systematic direction (6.1 higher on 7, lower on 10).
- In the largest disagreement, 6.1 applied the checks more literally (scope without a next step not counted as actionable).
- Both are different from the tutor's model (gpt-5.6-sol).
- Checks to watch in the human scoring: recommendation/trade_off (stated vs implied) and uncertainty/key_unknown (met 90%+).

## 2026-11-24 to 2026-11-25 · Socratic "scaffold" behavior; tutor kept unchanged for Germany

- Found in a Germany pre-launch test session: when a student was stuck or asked "what do you think?", the router chose the `scaffold` move with a target telling the tutor to present a model recommendation; the tutor did so.
- Router targets can also include evidence the student has not yet raised (e.g. "9% versus 7% reopen rate"), which the tutor repeats; and the router switched phase once after the evaluator said "stay".
- Real data: `scaffold` was about 21% of Spain's Socratic turns and about 9% of GSU's. In a random sample of 20 scaffold targets, most Spain targets handed over a candidate solution or decision rule; most GSU targets pointed the student toward evidence without answering.
- Decision (Navid, Dr. Hashemi, Anissa, 2026-11-25): keep the tutor unchanged for Germany so all cohorts use the same version; report scaffolding in the paper with exact rates.
- Follow-up for analysis: classify all real `scaffold` turns (points to evidence / gives a rule or calculation / gives a full solution) and include scaffold exposure in the analysis.
- Not changed: model, prompts, code. Latency reduction noted as future work (median Socratic reply about 28 s vs about 7 s control).

## 2026-11-24 · Germany enrollment

- Roster from Navid: 167 students (two of Navid's own test addresses removed first). Identifier: Username. Names and emails never stored in the database.
- `germany_2026_fall`: seed 20261124, block size 4, 84 Socratic / 83 control.
- `germany_2026_late` (14 spare codes for late enrollees): seed 20261125, block size 2, 7 / 7. Block size 2 chosen because Navid specified an even 7/7 split before randomization; the first dry run (block size 4) gave 8/6 and was not used.
- Spares are handed out in list order; the instructor never sees conditions. The student's Username is added to the private codes file when a spare is used.
- Test users (is_test = true, cohort `test`): 2 for Navid (one per condition), 5 control for AW.
- Distribution sheet made with `scripts/make_distribution_sheet.py` (no condition column).

## 2026-11-23 to 2026-11-24 · Scoring rubric: checklist version

- Replaced the 0-3 rubric with four yes/no checks per question; score = 1 + checks met (1-5); blank or off-topic answers recorded as missing. Developed on pretests only; the judge never sees condition, class or stage.
- 1.0.0: 79% of pilot scores were 4-5. 1.1.0: easy checks replaced. 1.2.0: three remaining easy checks tightened.
- 1.2.0 on 80 pretest answers x 2 runs: scores spread across 1-5; same score on both runs 83.5%, all within 1 point. On 40 hold-out answers not used for tuning: mean about 3, agreement 84.6%.
- Status: draft. Next: blind human sample, posttest scenario notes, team review, then freeze.

## 2026-11-22 · Germany content; primary language made required

- Germany Round 1 instrument `round1_support_delivery` 1.0.0 (pretest and tutor `support_platform`, posttest `delivery_partner`), and tutor scenario `support_platform` 1.0.0. Scenario key `support_platform` used because `customer_support` is already the GSU posttest.
- Learning objective written by AW in the format of earlier objectives; not reviewed by the full team.
- Primary language question in demographics made required (team decision).
- Checked on production with test users: demographics, pretest, tutor and posttest texts display correctly.

## 2026-11-20 · Primary language question added to demographics

- Optional question 6 in Round 1 demographics: "What is your primary language?" (free text, up to 100 characters).
- Stored in `demographic_response.primary_language` (migration `010`). The `submit_demographics` database function is unchanged; the API saves the answer to the row the function creates.
- Asked from this date only: Germany and later cohorts. Spain and GSU completed demographics earlier and have no answer.
- Change made after GSU Round 2 data collection, to avoid affecting students mid-study. Tested locally with test users before deploying.
- A version in the Round 2 survey was drafted and discarded before deployment (migration `009`, undone by `010`) **(check whether 009 was run)**.

## 2026-11-16 to 2026-11-18 · GSU hotel class Round 2

- 51 of 60 hotel-class students completed Round 2 by 2026-11-18; 6 in progress, 3 not started.
- All 325 Round 2 tutor turns completed; no failed turns.
- GSU invoice class: Round 2 not started as of 2026-11-18 (32 ready; 5 still in Round 1).

## 2026-11-12 to 2026-11-15 · GSU Round 2 enrollment

- Round 2 added for all GSU students with `scripts/add_round_two.py`, same content as Spain: `round2_packaging_painting` (pretest and tutor `packaging_waste`, posttest `historical_painting`). Students keep their Round 1 code and condition.
- Hotel class: 58 + 2 late adds; condition split 29 / 29 for the main roster.
- Invoice class (36 + 1 late add): initially missed, added 2026-11-15.
- Overlap students (in both GSU classes) do Round 2 once, with their hotel-class code. The overlap codes file was not given Round 2.
- Students who had not finished Round 1 were given Round 2 as well; it opens only after Round 1 is complete.

## 2026-11-10 to 2026-11-12 · OpenAI key rotated

- New OpenAI key set in Railway by Saber. Keys checked with `scripts/check_keys.py` (OpenAI, Supabase, LangSmith: pass).
- One test session hit a 401 (old key) during the redeploy. No participant sessions affected **(check: no real sessions with failed turns in that window)**.
- Model and prompts unchanged.

## 2026-11 · LangSmith tracing

- Tracing remains on at the request of the faculty investigators; keep LangSmith listed in the IRB documentation.

## 2026-11-03 (approx.) · GSU Round 1 launch **(check exact dates per cohort)**

- Hotel class (`gsu_2026_fall_a`, `gsu_2026_fall_b`, late adds `gsu_2026_fall_late`): `round1_hotel_support` (pretest and tutor `hotel_promotion`, posttest `customer_support`).
- Invoice class (`gsu_invoice_2026_fall`, late add `gsu_invoice_late`): `round1_invoice_access` (pretest and tutor `invoice_reconciliation`, posttest `employee_system_access`); started a few days after the hotel class.
- Randomization: stratified permuted blocks of 4 per roster; seeds recorded in the private codes files **(copy the seed values here)**.
- Students enrolled in both GSU classes (`gsu_invoice_overlap`, 7 students) kept their hotel-class condition, were not randomized for the invoice class, and are excluded from the invoice-class analysis.
- Assessment form widened from 760px to 1040px before launch.

## 2026-11-02 · GSU pre-launch tutor test

- See [GSU_PRELAUNCH_TEST_11_02_2026.md](GSU_PRELAUNCH_TEST_11_02_2026.md). Tutor sometimes supplies a key computed comparison; no prompt change, to keep the tutor identical across cohorts.

## Spain (policy/IR) **(add dates)**

- Both rounds complete. Round 1: `round1_energy_cooling`; Round 2: `round2_packaging_painting`.
- One student withdrew before randomization and completed the activity for course credit only; excluded from analysis.

---

## Template

```
## YYYY-MM-DD · Short title

- What happened or changed.
- Why.
- Who was affected (cohorts, number of participants), or "test users only".
- Files, migrations or commits involved.
```
