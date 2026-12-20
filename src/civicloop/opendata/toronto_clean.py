"""Turn one saved snapshot into a clean CSV that PostgreSQL can load.

Handles three known quirks in the published file:
  1. Windows-1252 encoding, not UTF-8.
  2. Division or section names that contain an unquoted comma, so the row
     arrives with 10 fields and not 9.
  3. "Unknown" and "Intersection" used as placeholders.
"""
import argparse
import csv
import io
import pathlib
import re
import zipfile

COLUMNS = ["snapshot_date", "row_no", "created_at", "status", "postal_fsa", "street_1",
           "street_2", "ward_name", "ward_no", "request_type", "division", "section"]

EXPECTED = ["Creation Date", "Status", "First 3 Chars of Postal Code", "Intersection Street 1",
            "Intersection Street 2", "Ward", "Service Request Type", "Division", "Section"]
MAX_REJECTED = 0.01  # stop if more than 1% of rows cannot be read


def check_header(header):
    """Stop if the City adds, renames or reorders a column."""
    if [h.strip().lstrip("\ufeff").lower() for h in header] != [h.lower() for h in EXPECTED]:
        raise ValueError(f"Unexpected columns: {header}")


def repair(row):
    """Rejoin a 10-field row at the one place a name was split by ', '."""
    if len(row) == 9:
        return row
    if len(row) == 10:
        splits = [i for i in range(7, 10) if row[i].startswith(" ")]
        if len(splits) == 1:
            i = splits[0]
            return row[:i - 1] + [row[i - 1] + "," + row[i]] + row[i + 1:]
    return None


def blank(value, *placeholders):
    value = value.strip()
    return "" if value in placeholders else value


def clean_rows(text, snapshot_date):
    """Yield clean rows. Rows that cannot be repaired are yielded as (None, raw)."""
    reader = csv.reader(io.StringIO(text))
    check_header(next(reader))
    for n, raw in enumerate(reader, 1):
        if not raw:
            continue
        row = repair(raw)
        if row is None:
            yield None, raw
            continue
        created, status, fsa, s1, s2, ward, rtype, division, section = row
        m = re.match(r"(.+) \((\d{2})\)$", ward.strip())
        yield [snapshot_date, n, created.strip()[:19], status.strip(),
               blank(fsa, "Intersection"), s1.strip(), s2.strip(),
               m[1] if m else "", int(m[2]) if m else "",
               rtype.strip(), blank(division, "Unknown"), section.strip()], raw


def run(zip_path, out_path, max_rejected=MAX_REJECTED):
    zip_path = pathlib.Path(zip_path)
    found = re.search(r"(\d{4}-\d{2}-\d{2})", zip_path.name)
    if not found:
        raise ValueError(f"{zip_path.name} has no date in its name")
    snapshot_date = found[1]
    with zipfile.ZipFile(zip_path) as z:
        member = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        text = z.read(member).decode("cp1252")
    good = bad = 0
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for row, raw in clean_rows(text, snapshot_date):
            if row is None:
                bad += 1
                print("rejected:", raw)
            else:
                good += 1
                w.writerow(row)
    print(f"{good:,} rows written, {bad:,} rejected")
    if bad > max_rejected * (good + bad):
        raise ValueError(f"{bad:,} of {good + bad:,} rows rejected; check the file before loading it")
    return good, bad


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot")
    p.add_argument("output")
    a = p.parse_args()
    run(a.snapshot, a.output)
