"""Store sheet counts and independent supervisor acceptance."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

UPSERT = """
INSERT INTO runs (job, sheets) VALUES (?, ?)
ON CONFLICT(job) DO UPDATE SET sheets=excluded.sheets
"""


def counts(packet):
    """Yield validated fields owned by the printer counter."""
    for row in json.loads(packet.read_text(encoding="utf-8")):
        job, sheets = row["job"], row["sheets"]
        if not isinstance(job, str) or not job or type(sheets) is not int or not 0 <= sheets < 2**63:
            raise ValueError("expected a job and a nonnegative integer sheet count")
        yield job, sheets


def main():
    """Initialize a catalog, receive counts, mark acceptance, or inspect runs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "receive", "accept", "show"])
    parser.add_argument("catalog", type=Path)
    parser.add_argument("input", nargs="?")
    args = parser.parse_args()
    if (args.action in {"receive", "accept"}) != (args.input is not None):
        parser.error("receive and accept require one argument")
    try:
        uri = args.catalog.resolve().as_uri() + ("?mode=rwc" if args.action == "init" else "?mode=rw")
        with closing(sqlite3.connect(uri, uri=True)) as db, db:
            if args.action == "init":
                db.execute("CREATE TABLE IF NOT EXISTS runs(job TEXT PRIMARY KEY, sheets INTEGER NOT NULL,"
                           " accepted INTEGER NOT NULL DEFAULT 0)")
            elif args.action == "receive":
                db.executemany(UPSERT, counts(Path(args.input)))
            elif args.action == "accept":
                if db.execute("UPDATE runs SET accepted=1 WHERE job=?", (args.input,)).rowcount == 0:
                    raise ValueError(f"unknown print run: {args.input}")
            else:
                rows = db.execute("SELECT job, sheets, accepted FROM runs ORDER BY job")
                print(json.dumps([{"job": job, "sheets": sheets, "accepted": bool(accepted)}
                                  for job, sheets, accepted in rows]))
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")
    return 0
