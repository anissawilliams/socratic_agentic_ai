"""Match the Germany Round 2 roster against the students enrolled in Round 1.

    python scripts/match_round2_roster.py --new germany_round_2.csv \
        --enrolled germany_known_enrollees.csv --out out/

Matches on username first, then checks the names agree (normalized: case,
spacing, umlauts/ß, accents). Students the username misses are tried by
first + last name. Writes round2_roster_match.csv with one row per student and
a status column, and prints a summary.
"""
import argparse, csv, re, unicodedata
from pathlib import Path

SUBS = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}

def norm(s: str) -> str:
    s = (s or "").strip().lower()
    for k, v in SUBS.items():
        s = s.replace(k, v)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]+", " ", s).strip()

def key(r):  # last name + first given name
    first = norm(r["First name"]).split()
    return (norm(r["Last name"]), first[0] if first else "")

def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return [r for r in csv.DictReader(f) if (r.get("First name") or "").strip()]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True); ap.add_argument("--enrolled", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    new, enr = read(a.new), read(a.enrolled)
    enr_user = {r["Username"].strip().lower(): r for r in enr}
    enr_name = {}
    for r in enr:
        enr_name.setdefault(key(r), []).append(r)
    used, rows = set(), []
    for r in new:
        u = r["Username"].strip().lower()
        name = f'{r["First name"]} {r["Last name"]}'
        e = enr_user.get(u)
        if e:
            same = key(e) == key(r)
            status = "enrolled" if same else "enrolled - name differs, check"
        else:
            cands = [c for c in enr_name.get(key(r), []) if c["Username"].lower() not in used]
            e = cands[0] if len(cands) == 1 else None
            status = ("enrolled - matched by name, username differs, check" if e
                      else "duplicate name, check" if cands else "not enrolled")
        if e: used.add(e["Username"].lower())
        rows.append({"status": status, "name_new_roster": name, "username_new_roster": r["Username"],
                     "username_enrolled": e["Username"] if e else "",
                     "name_enrolled": f'{e["First name"]} {e["Last name"]}' if e else "",
                     "quiz2_dec3": r.get("Quiz2 (Dec3)", "")})
    for r in enr:
        if r["Username"].lower() not in used:
            rows.append({"status": "enrolled, not on new roster", "name_new_roster": "", "username_new_roster": "",
                         "username_enrolled": r["Username"], "name_enrolled": f'{r["First name"]} {r["Last name"]}',
                         "quiz2_dec3": ""})
    order = ["not enrolled", "enrolled, not on new roster", "duplicate name, check"]
    rows.sort(key=lambda x: (order.index(x["status"]) if x["status"] in order else
                             (3 if "check" in x["status"] else 4), x["name_new_roster"] or x["name_enrolled"]))
    with open(a.out / "round2_roster_match.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(f"New roster: {len(new)}  Enrolled list: {len(enr)}")
    for s, n in Counter(x["status"] for x in rows).most_common(): print(f"  {n:4d}  {s}")
    for x in rows:
        if x["status"] != "enrolled":
            print(" -", x["status"], "|", x["name_new_roster"] or x["name_enrolled"],
                  "|", x["username_new_roster"] or x["username_enrolled"], "| quiz2:", x["quiz2_dec3"])

if __name__ == "__main__":
    main()
