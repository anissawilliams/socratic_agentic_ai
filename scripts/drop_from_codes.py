"""Write a copy of a codes CSV without the listed students (e.g. students who dropped).

    python scripts/drop_from_codes.py --codes rosters/output/<germany codes>.csv \
        --drop aafanasi --drop efreiin3 --drop jwesthue \
        --drop artur.afanasiev@uni-muenster.de --drop e.vonneuhoff@uni-muenster.de \
        --drop j.westhues@uni-muenster.de \
        --expect 3 --out rosters/output/germany_round2_codes.csv

Matches the 'student_id' column (or 'email' in older codes files), as a username or an email, case-insensitive.
Stops without writing unless exactly --expect students are removed, so a typo can't slip through.
"""
import argparse, csv
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--codes", type=Path, required=True)
ap.add_argument("--drop", action="append", required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--expect", type=int, required=True, help="number of students that should be removed")
a = ap.parse_args()
drop = {d.strip().lower() for d in a.drop}
with a.codes.open(newline="", encoding="utf-8") as f:
    r = csv.DictReader(f); rows = list(r); fields = r.fieldnames
ID_COL = next((c for c in ("student_id", "email") if c in fields), None)
if ID_COL is None:
    raise SystemExit(f"No student_id or email column in {a.codes} (found: {fields})")
ident = lambda row: row[ID_COL].strip().lower()
removed = [row for row in rows if ident(row) in drop or ident(row).split("@")[0] in drop]
kept = [row for row in rows if row not in removed]
hit = {ident(x) for x in removed} | {ident(x).split("@")[0] for x in removed}
missing = drop - hit
students = {ident(x).split("@")[0] for x in removed}
print(f"{len(rows)} rows in, {len(removed)} removed, {len(kept)} kept")
for x in removed: print("  removed:", x[ID_COL], x["condition"])
if len(removed) != a.expect:
    raise SystemExit(f"Expected to remove {a.expect}, removed {len(removed)}; nothing written. Unmatched values: {sorted(missing)}")
with a.out.open("x", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(kept)
print("wrote", a.out)
