"""Make the sheet an instructor uses to hand out study codes.

Joins the class roster (names, emails) with the private codes file on the
roster identifier. The output has what the instructor needs and nothing else:
no condition, no database ids, no block or seed. Spares come out as a numbered
list of codes only, to hand out in order.

    python -m scripts.make_distribution_sheet \
      --roster rosters/germany_roster.csv --codes rosters/output/germany_2026_fall_codes.csv \
      --id-column Username --output rosters/output/germany_2026_fall_distribution.csv

    python -m scripts.make_distribution_sheet \
      --codes rosters/output/germany_2026_late_codes.csv --spares \
      --output rosters/output/germany_2026_late_spares.csv

The output links students to codes: keep it in rosters/ and share it only
through restricted, approved storage.
"""

import argparse
import csv
from pathlib import Path


def read_csv(path: Path) -> tuple[list[dict], list[str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        return list(reader), list(reader.fieldnames or [])


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--codes", type=Path, required=True, help="private codes file from enrollment")
    p.add_argument("--roster", type=Path, help="class roster with names and emails")
    p.add_argument("--id-column", default="Username", help="roster column used at enrollment")
    p.add_argument("--spares", action="store_true", help="numbered list of spare codes, no roster")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()

    codes, _ = read_csv(args.codes)
    args.output.parent.mkdir(parents=True, exist_ok=True)

    if args.spares:
        with args.output.open("x", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["spare_number", "participant_code", "given_to (fill in)", "date_given"])
            for n, row in enumerate(codes, start=1):
                writer.writerow([n, row["participant_code"], "", ""])
        print(f"{len(codes)} spare codes -> {args.output} (hand out in this order)")
        return

    if not args.roster:
        p.error("--roster is required unless --spares")
    roster, columns = read_csv(args.roster)
    lookup = {c.strip().lower(): c for c in columns}
    id_col = lookup.get(args.id_column.strip().lower())
    if not id_col:
        raise SystemExit(f"{args.roster}: no '{args.id_column}' column (found: {', '.join(columns)})")
    keep = [c for c in columns if c.strip()]  # names, username, email, as in the roster

    code_by_id = {row["student_id"].strip(): row["participant_code"] for row in codes}
    rows, missing = [], []
    for r in roster:
        ident = (r.get(id_col) or "").strip()
        if not ident:
            continue
        if ident not in code_by_id:
            missing.append(ident)
            continue
        rows.append({**{c: r.get(c, "") for c in keep}, "participant_code": code_by_id.pop(ident)})

    if missing:
        raise SystemExit(f"{len(missing)} roster rows have no code (enroll them first); nothing written.")
    if code_by_id:
        raise SystemExit(f"{len(code_by_id)} codes have no roster row (wrong roster?); nothing written.")

    with args.output.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=keep + ["participant_code"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} students -> {args.output}")


if __name__ == "__main__":
    main()