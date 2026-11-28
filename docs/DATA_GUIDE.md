# Study data guide

How the Socratic tutor study's data is organized, how to query it, and how to
back it up. Written for whoever takes over the analysis. Last updated
2026-11-28 by Anissa Williams.

The diagram (`data_model.png`, source `data_model.mmd`) shows the main tables
and key columns, not every column. For the full, current list, run:

```sql
select table_name, column_name, data_type
from information_schema.columns
where table_schema = 'public'
order by table_name, ordinal_position;
```

![Study data model](data_model.png)

## Where everything lives

| What | Where | Who may see it |
|---|---|---|
| Study database (all responses, tutor turns, evaluator and router records) | Supabase (Postgres), project in ca-central-1 | Research team |
| Live app (tutor, tests, survey) | Railway: FastAPI backend and React frontend | Research team |
| Model calls and traces | OpenAI account; LangSmith project `socratic-tutor-app` | Research team |
| Rosters and codes files (link students to codes) | `rosters/` in the repo folder, git-ignored, never in the database | Only the people who enroll and distribute codes |
| CSV exports | `analysis/data/<date>/`, git-ignored; shared copy in the team's restricted Drive folder | Research team |
| Code, content (scenarios, tests, survey), analysis notebooks, judge | GitHub repo | Research team |
| Decisions, dates, seeds, incidents | `docs/STUDY_LOG.md` | Research team |

Student names, emails and student IDs are **never** in the database. The only
link between a student and their data is the private codes file.

## How the data fits together

- **study_subject**: one row per real person. `is_test = true` marks test users.
- **study_participant**: a sign-in code (stored hashed). A person enrolled in two classes has two codes but one study_subject.
- **study_participation**: one row per person per round, with the cohort, the assigned condition, the content keys and the current `status`.
- **demographic_response**: once per person, at the start of Round 1.
- **assessment_attempt** and **assessment_answer**: the pretest and posttest, four answers each.
- **tutor_session** and **tutor_turn**: the conversation with the tutor.
- **response_evaluation** and **routing_decision**: what the Socratic tutor's evaluator and router decided on each turn (Socratic condition only). The two `*_avoid_repeating` tables are lists attached to those records.
- **survey_response**: the final survey, Round 2 only.

## Rules that trip people up

1. **Always exclude test users:** join `study_subject` and filter `is_test = false`.
2. **Excluded from analysis:** cohort `gsu_invoice_overlap` (students already in the GSU hotel class; kept their condition, not randomized for the invoice class), and one Spain subject who withdrew before randomization. Both are listed in `analysis/study_data.py` (`EXCLUDED_COHORTS`, `EXCLUDED_SUBJECTS`).
3. **Status words differ by table:** a finished participation is `complete`; a successful tutor turn is `completed`.
4. **Codes files store the Round 1 participation ID.** To match a Round 2 record to a student, join back to that person's Round 1 participation (example below).
5. **`tutor_response` can contain the raw model output** (reasoning plus text). `analysis/study_data.py` extracts the text the student saw; do the same if you read it directly.
6. **Cohort codes map to class groups** in `COHORT_GROUPS` in `analysis/study_data.py`. Add every new cohort there, or it appears under its raw code.
7. **Round 2 for students in two classes** happens once, under their GSU hotel-class code.
8. **Conditions:** `scenario_questioning` = Socratic tutor, `direct_chat` = control assistant. Never show conditions in anything sent to instructors or students.

## Common queries

**Enrollment by cohort and condition**
```sql
select p.cohort_code, p.round_number, p.assigned_condition_code, count(*)
from study_participation p
join study_subject s on s.id = p.study_subject_id and s.is_test = false
group by 1, 2, 3
order by 1, 2, 3;
```

**Progress: who is at which step**
```sql
select p.cohort_code, p.round_number, p.status, count(*)
from study_participation p
join study_subject s on s.id = p.study_subject_id and s.is_test = false
group by 1, 2, 3
order by 1, 2, 3;
```

**Unfinished students, with the Round 1 ID needed to find them in the codes file**
```sql
select p.cohort_code, p.round_number, p.status, r1.id as round1_participation_id
from study_participation p
join study_subject s on s.id = p.study_subject_id and s.is_test = false
join study_participation r1
  on r1.study_subject_id = p.study_subject_id and r1.round_number = 1
 and r1.cohort_code = p.cohort_code
where p.round_number = 2 and p.status <> 'complete';
```
Then match `round1_participation_id` to `study_participation_id` in the private
codes files (`rosters/output/*_codes.csv`) to get the student ID.

**Failed tutor turns**
```sql
select t.status, count(*)
from tutor_turn t
join tutor_session ts on ts.id = t.tutor_session_id
join study_participation p on p.id = ts.study_participation_id
join study_subject s on s.id = p.study_subject_id and s.is_test = false
group by 1;
```

**One conversation, turn by turn, with the evaluator and router decisions**
```sql
select t.turn_number, t.student_message, e.decision_code, r.action_code,
       r.move_type_code, r.target, t.tutor_response
from tutor_turn t
left join response_evaluation e on e.tutor_turn_id = t.id
left join routing_decision r on r.tutor_turn_id = t.id
where t.tutor_session_id = '<tutor_session id>'
order by t.turn_number;
```

**How often the router used each move (for example `scaffold`)**
```sql
select p.cohort_code, r.move_type_code, count(*)
from routing_decision r
join tutor_turn t on t.id = r.tutor_turn_id
join tutor_session ts on ts.id = t.tutor_session_id
join study_participation p on p.id = ts.study_participation_id
join study_subject s on s.id = p.study_subject_id and s.is_test = false
group by 1, 2
order by 1, 3 desc;
```

**Surveys submitted per day**
```sql
select date(r.submitted_at), count(*)
from survey_response r
join study_subject s on s.id = r.study_subject_id and s.is_test = false
group by 1
order by 1 desc;
```

## Analysis workflow

1. Export: `python -m analysis.export_study_data --out analysis/data/<YYYY-MM-DD>` (needs the backend `.env`; run locally, never in Colab).
2. Copy that dated folder to the team's restricted Drive folder.
3. Run `analysis/study_analysis.ipynb` (also `study_summary.ipynb`) locally or in Colab. The first cell lists any cohort missing from `COHORT_GROUPS`.
4. Scoring: `analysis/judge/` (checklist rubric, judge model gpt-6.1-sol). Pretests only until the rubric is frozen; the judge refuses posttests before that. `analysis/value_based_judge/` is the VALUE-rubric comparison, not a scorer.

## Data dump (full backup)

Do both, and store the result in the PI's or the lab's approved storage, not a
personal account. The backup contains students' written answers.

**1. Database backup (complete, restorable)**
```bash
pg_dump "postgresql://postgres.<project-ref>:<password>@<pooler-host>:5432/postgres" \
  --no-owner --no-privileges --format=custom \
  --file "socratic_study_$(date +%Y-%m-%d).dump"
```
Use the session pooler connection string from Supabase (Project Settings, Database).
Check the file is not 0 KB. To check it can be read: `pg_restore --list <file> | head`.

**2. CSV export (readable without a database)**
```bash
python -m analysis.export_study_data --out analysis/data/<YYYY-MM-DD>
```

**Also keep:** the private `rosters/` folder (codes files, rosters, distribution
sheets), in the same approved storage, separate from the shared analysis folder.

## Handover checklist

- [ ] Supabase project: add the PI or a lab account as owner (the free plan has no automatic backups).
- [ ] Railway project: add the PI or a lab account.
- [ ] OpenAI and LangSmith: keys and billing under a lab or PI account.
- [ ] GitHub repo: transfer to a lab organization, or add the team as admins.
- [ ] Final database dump and CSV export, in approved storage.
- [ ] `rosters/` folder, in approved storage.
- [ ] Shared Drive folder owned by the PI or lab, not a student account.
