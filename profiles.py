"""Local socket-activated adapter. No network, schema changes or default profiles."""
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import sys


def authorize(op, table, column, database, origin):
    if origin is not None:
        return sqlite3.SQLITE_DENY
    if op in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_TRANSACTION):
        return sqlite3.SQLITE_OK
    if database == "main" and table == "station_profiles":
        if op == sqlite3.SQLITE_READ and column in ("station_alias", "profile", "updated_at"):
            return sqlite3.SQLITE_OK
        if op == sqlite3.SQLITE_UPDATE and column in ("profile", "updated_at"):
            return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def valid_change(data):
    return (set(data) == {"action", "station", "profile", "expected", "revision"}
            and data["action"] == "set_profile"
            and data["profile"] in ("adult", "child")
            and data["expected"] in ("adult", "child")
            and data["profile"] != data["expected"]
            and re.fullmatch(r"[0-9T:Z.+-]{1,64}", data["revision"]))


def handle(data, aliases, path):
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        return {"error": "invalid"}
    listing = data == {"action": "profiles"}
    if not listing and (not valid_change(data) or data["station"] not in aliases):
        return {"error": "invalid"}
    uri = path.as_uri() + ("?mode=ro" if listing else "?mode=rw")
    with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.set_authorizer(authorize)
        if not listing:
            revision = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
            changed = db.execute(
                "UPDATE station_profiles SET profile=?, updated_at=? "
                "WHERE station_alias=? AND profile=? AND updated_at=?",
                (data["profile"], revision, data["station"], data["expected"], data["revision"]))
            if changed.rowcount != 1:
                return {"error": "conflict"}
        rows = {}
        for alias in aliases if listing else [data["station"]]:
            row = db.execute(
                "SELECT profile,updated_at FROM station_profiles WHERE station_alias=?", (alias,)).fetchone()
            if row and row[0] in ("adult", "child") and isinstance(row[1], str) and re.fullmatch(r"[0-9T:Z.+-]{1,64}", row[1]):
                rows[alias] = dict(profile=row[0], revision=row[1])
        return {"profiles": rows}


def main():
    try:
        aliases = os.environ["STATION_ALIASES"].split(",")
        line = sys.stdin.buffer.readline(2049)
        if (len(aliases) > 64 or not all(re.fullmatch("[a-z0-9_-]{1,40}", k) for k in aliases)
                or len(line) > 2048 or not line.endswith(b"\n")):
            raise ValueError()
        return handle(json.loads(line), aliases, Path(os.environ["STATION_DB"]))
    except (OSError, KeyError, ValueError, RecursionError, sqlite3.Error):
        return {"error": "unavailable"}


if __name__ == "__main__":
    print(json.dumps(main()), flush=True)
