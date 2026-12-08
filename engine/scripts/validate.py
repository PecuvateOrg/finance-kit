"""Check every bank-line file under the books root. Exit 1 on any problem.

Usage: python3 engine/scripts/validate.py [entity_id ...]   (no args = every entity)

Year files (companies with no ledger software) — checks per account: exact header; every row passes books_io.check_row (required fields, ISO dates, 2dp amounts,
no unmasked numbers); source_line_key unique across all year files; each row sits in the FY file its date
belongs to; every included row's account_code is a code in accounts/account_map.json (the chart is required once
there are year files — names alone are not codes, 2026-10-19); where balance_after is present on consecutive rows, previous balance + amount = balance.
Ledger companies (companies whose books are kept in a ledger platform) — posted_index.csv + pending.csv: keys unique, no key in both, amounts 2dp,
pending rows pass check_row (masked text), each pending line opens from a balance held by an index or pending line in the 7 days before it.
An account with nothing to check is reported as such, never as PASS.
"""
import csv, json, sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import books_io as b


def chart_codes(entity_id):
    """Codes in a no-ledger company's chart ({"accounts": [{"code": ...}]}), or None if it has none."""
    f = b.books_root() / entity_id / "accounts" / "account_map.json"
    if not f.exists():
        return None
    data = json.loads(f.read_text())
    return {a["code"] for a in data["accounts"]} if isinstance(data, dict) else None


def validate_account(entity_id, acc_dir, ye):
    problems, seen, chain = [], {}, []
    codes = chart_codes(entity_id)
    year_files = sorted(acc_dir.glob("FY*.csv"))
    if codes is None and year_files:  # a ledger company keeps its chart in the ledger, and has no year files
        problems.append("no chart of accounts (accounts/account_map.json): set it up first (50_year_end step 2), "
                        "then code every line against it")
    for f in year_files:
        with f.open(newline="") as fh:
            r = csv.DictReader(fh)
            if r.fieldnames != b.COLUMNS:
                problems.append(f"{f}: header differs from books_io.COLUMNS")
                continue
            rows = list(r)
        for i, row in enumerate(rows, 2):
            where = f"{f.name}:{i}"
            if None in row or None in row.values():  # a cut or over-long row would otherwise be read as blanks
                problems.append(f"{where} has the wrong number of cells (expected {len(b.COLUMNS)})")
            problems += [f"{where} {e}" for e in b.check_row(row)]
            if row["include_status"] == "included":
                if codes is not None and row["account_code"] not in codes:
                    problems.append(f"{where} account_code {row['account_code']!r} is not in the chart of accounts")
            k = row["source_line_key"]
            if k in seen:
                problems.append(f"{where} duplicate source_line_key {k} (first at {seen[k]})")
            seen[k] = where
            if row["txn_date"] and b._DATE.match(row["txn_date"]) and b.fy_label(row["txn_date"], ye) != f.stem:
                problems.append(f"{where} dated {row['txn_date']} but filed in {f.stem}")
        chain += [dict(r, _where=f"{f.name}:{i}") for i, r in enumerate(rows, 2)]
    # the chain runs across year files: the first line of a year follows the last line of the one before
    problems += chain_breaks(chain)
    ledger_problems, n_ledger = ledger_files(acc_dir)
    return problems + ledger_problems, len(seen) + n_ledger


def chain_breaks(rows):
    """Consecutive rows with balances: previous balance + amount must equal the balance."""
    out = []
    for prev, row in zip(rows, rows[1:]):
        if prev["balance_after"] and row["balance_after"] and not b.check_row(prev) and not b.check_row(row):
            if Decimal(prev["balance_after"]) + Decimal(row["amount"]) != Decimal(row["balance_after"]):
                out.append(f"{row.get('_where') or row['source_line_key']} balance chain broken: "
                           f"{prev['balance_after']} + {row['amount']} != {row['balance_after']}")
    return out


def ledger_files(acc_dir):
    problems = []
    idx, pend = b._read_csv(acc_dir / "posted_index.csv"), b._read_csv(acc_dir / "pending.csv")
    if (acc_dir / "posted_index.csv").exists():
        with (acc_dir / "posted_index.csv").open(newline="") as fh:
            if next(csv.reader(fh)) != b.INDEX_COLUMNS:
                problems.append("posted_index.csv: header differs from books_io.INDEX_COLUMNS")
    keys = {}
    for name, rows in (("posted_index", idx), ("pending", pend)):
        for i, r in enumerate(rows, 2):
            where = f"{name}.csv:{i}"
            k = r["source_line_key"]
            if k in keys:
                problems.append(f"{where} key {k} also at {keys[k]}")
            keys[k] = where
            errs = b.check_row(r) if name == "pending" else b.check_row({**r, "source": "index"})
            if name == "posted_index" and b.unmasked(r.get("exclude_reason")):
                errs.append("exclude_reason holds an unmasked number")
            problems += [f"{where} {e}" for e in errs]
    # The index is NOT one ordered chain: migrated history is stored by settlement date while Starling's running
    # balance follows transaction time, and card exports carry no running balance (checked 2026-10-13). Held
    # lines also sit BETWEEN posted ones (a 1p test held while later lines post, 2026-11-18), so pending is not a
    # chain of its own either. Rule: every pending line with a balance must open from a balance some index or
    # pending line holds on its own day or the 7 days before (opening = balance - amount).
    from datetime import date, timedelta
    known = [(r["txn_date"], Decimal(r["balance_after"])) for r in idx + pend
             if r["balance_after"] and b._DATE.match(r["txn_date"] or "")]
    for r in pend:
        if not (r["balance_after"] and b._DATE.match(r["txn_date"] or "")) or b.check_row(r):
            continue
        d = r["txn_date"]
        lo = (date.fromisoformat(d) - timedelta(days=7)).isoformat()
        opening = Decimal(r["balance_after"]) - Decimal(r["amount"])
        if not any(lo <= kd <= d and kb == opening for kd, kb in known):
            problems.append(f"pending {r['source_line_key']}: no line holds its opening balance {opening} "
                            f"between {lo} and {d} (missing line?)")
    return problems, len(idx) + len(pend)


def main(entities):
    root = b.books_root()
    entities = entities or sorted(p.name for p in root.iterdir() if (p / "entity.json").exists())
    bad = 0
    for e in entities:
        ye = b.entity(e)["year_end_month"]
        for acc in sorted(p for p in (root / e / "bank").glob("*") if p.is_dir()):
            problems, n = validate_account(e, acc, ye)
            print(f"{'FAIL' if problems else 'PASS' if n else 'EMPTY'}  {e}/{acc.name}  {n} lines"
                  + ("" if n or problems else "  (nothing to check)"))
            for p in problems:
                print(f"      {p}")
            bad += bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    main(sys.argv[1:])
