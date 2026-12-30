"""One local request per socket connection. The web process has no access to the DB or service keys."""
from contextlib import closing
from datetime import datetime, timezone, timedelta
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import tomllib

ACTIONS = {
    "reminders": (), "remind": ("title", "at"),
    "complete": ("id", "status", "at"), "snooze": ("id", "status", "at", "minutes"),
    "pager": (), "pager_read": ("id",), "pager_send": ("recipient", "text"),
    "feeds": (), "feed_set": ("name", "revision", "enabled", "adult"),
    "light": ("mode",), "services": (),
    "ring": ("color","brightness","effect","seconds"),
    "clock": ("mode","degrees","minutes"),
}
RPC_BUDGET_SECS = 6.0
MIN_RPC_SECS = 0.5
DEFAULT_UNITS = ("station-panel", "station-companion-mcp")
UNIT_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9@_.-]{0,63}")
WRITABLE = {"reminders": ("status", "remind_at_utc", "fired_at_utc"), "pager_messages": ("status",)}
STAMP = "%Y-%m-%dT%H:%M:%SZ"


def authorize(op, table, column, db, trigger):
    if trigger is not None:
        return sqlite3.SQLITE_DENY
    if op in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_TRANSACTION):
        return sqlite3.SQLITE_OK
    if db == "main":
        if op == sqlite3.SQLITE_READ and table in (*WRITABLE, "station_profiles"):
            return sqlite3.SQLITE_OK
        if op == sqlite3.SQLITE_INSERT and table == "reminders":
            return sqlite3.SQLITE_OK
        if op == sqlite3.SQLITE_UPDATE and column in WRITABLE.get(table, ()):
            return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def expect(ok, error="invalid"):
    if not ok:
        raise ValueError(error)


def text(value, limit):
    value = value.strip()
    expect(0 < len(value) <= limit and not re.search(r"[\x00-\x08\x0b-\x1f\x7f]", value))
    return value


def configured_units(cfg):
    raw = os.environ.get("STATION_UNITS")
    if raw is not None:
        items = [unit.strip().removesuffix(".service") for unit in raw.split(",")]
    elif cfg.get("panel_units") is not None:
        raw_list = cfg["panel_units"]
        expect(isinstance(raw_list, list) and all(isinstance(x, str) for x in raw_list), "unavailable")
        items = [unit.strip().removesuffix(".service") for unit in raw_list]
    else:
        return DEFAULT_UNITS
    expect(1 <= len(items) <= 16 and all(UNIT_RE.fullmatch(unit) for unit in items)
           and len(set(items)) == len(items), "unavailable")
    return tuple(items)


def pager_enabled(cfg):
    flag = os.environ.get("STATION_PAGER_ENABLED", "")
    if flag != "":
        expect(flag in ("0", "1"), "unavailable")
        return flag == "1"
    if "pager_enabled" in cfg:
        expect(type(cfg["pager_enabled"]) is bool, "unavailable")
        return cfg["pager_enabled"]
    return bool(os.environ.get(cfg.get("telegram_bot_token_env", "TELEGRAM_BOT_TOKEN")))


def service_states(units):
    args = ["/usr/bin/systemctl", "show", "-p", "Id,LoadState,ActiveState"]
    result = subprocess.run(args + [unit + ".service" for unit in units], env={"LC_ALL": "C"},
                            capture_output=True, timeout=2, text=True)
    states = {name: "unknown" for name in units}
    for block in result.stdout.strip().split("\n\n"):
        fields = dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
        name = fields.get("Id", "").removesuffix(".service")
        if name in states:
            states[name] = "absent" if fields.get("LoadState") == "not-found" else fields.get("ActiveState", "unknown")
    return {"services": states}


def call(cfg, station, name, args, timeout=5.0):
    expect(timeout >= MIN_RPC_SECS, "unavailable")
    end = time.monotonic() + timeout
    host, port = cfg["listen"].rsplit(":", 1)
    peer = http.client.HTTPConnection(host, int(port), timeout=timeout)
    body = dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name=name, arguments=args))
    try:
        peer.request("POST", "/mcp/" + station, json.dumps(body).encode(), {
            "Content-Type": "application/json", "Authorization": "Bearer " + os.environ["COMPANION_MCP_TOKEN"]})
        res = peer.getresponse()
        expect(res.status == 200, "unavailable")
        rem = end - time.monotonic()
        expect(rem > 0, "unavailable")
        if peer.sock is not None:
            peer.sock.settimeout(rem)
        raw = res.read(65537)
        expect(time.monotonic() <= end, "unavailable")
        data = json.loads(raw)
        result = data["result"]
        expect(data.get("id") == 1 and result.get("isError") is False, "unconfirmed")
        return result["content"][0]["text"]
    finally:
        peer.close()


def feeds(data, cfg, path):
    catalog = {item["name"]: item for item in cfg.get("feeds", [])}
    expect(len(catalog) == len(cfg.get("feeds", [])), "unavailable")
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        raw = path.read_bytes()
        revision = hashlib.sha256(raw).hexdigest()
        doc = json.loads(raw)
        expect(set(doc) == set(catalog) and all(set(v) == {"enabled", "adult"} and
               all(type(x) is bool for x in v.values()) for v in doc.values()), "unavailable")
        if data["action"] == "feed_set":
            expect(data["revision"] == revision, "conflict")
            name = data["name"]
            expect(name in catalog and all(data[k] in ("0", "1") for k in ("enabled", "adult")))
            doc[name] = {k: data[k] == "1" for k in ("enabled", "adult")}
            raw = json.dumps(doc, sort_keys=True, ensure_ascii=False).encode()
            st = path.stat()
            fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".policy-")
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(raw)
                    stream.flush()
                    os.fsync(stream.fileno())
                    os.fchmod(stream.fileno(), stat.S_IMODE(st.st_mode))
                    if st.st_gid != os.getegid():
                        try:
                            os.fchown(stream.fileno(), -1, st.st_gid)
                        except PermissionError:
                            pass
                os.replace(tmp, path)
            finally:
                Path(tmp).unlink(missing_ok=True)
            revision = hashlib.sha256(raw).hexdigest()
        return dict(revision=revision, feeds=[dict(name=k, rubric=v.get("rubric",""), **doc[k])
                                              for k,v in catalog.items()])


def reminders(db, data, station, adult):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    action = data["action"]
    if action == "reminders":
        rows = db.execute(
            "SELECT id,title,status,remind_at_utc AS at,station_alias IS NULL AS shared "
            "FROM reminders WHERE (station_alias=? OR (? AND station_alias IS NULL)) "
            "AND status IN ('scheduled','fired') ORDER BY remind_at_utc,id LIMIT 101",
            (station, adult),
        ).fetchall()
        return {"items": [dict(row) for row in rows[:100]], "more": len(rows) > 100}
    if action == "remind":
        title = text(data["title"], 240)
        due = datetime.strptime(data["at"], STAMP).replace(tzinfo=timezone.utc)
        expect(now < due <= now + timedelta(days=3660))
        stamp = due.strftime(STAMP)
        expect(stamp == data["at"])
        db.execute("INSERT INTO reminders(title,event_at_utc,remind_at_utc,status,created_at,station_alias) "
                   "VALUES(?,?,?,'scheduled',?,?)", (title,stamp,stamp,now.strftime(STAMP),station))
    else:
        expect(data["status"] in ("fired", "scheduled"))
        if action == "complete":
            cursor = db.execute(
                "UPDATE reminders SET status='acked' "
                "WHERE id=? AND status=? AND remind_at_utc=? "
                "AND (station_alias=? OR (? AND station_alias IS NULL))",
                (data["id"], data["status"], data["at"], station, adult),
            )
        else:
            expect(data["minutes"] in ("10", "30", "60"))
            later = now + timedelta(minutes=int(data["minutes"]))
            cursor = db.execute(
                "UPDATE reminders SET status='scheduled',fired_at_utc=NULL,remind_at_utc=? "
                "WHERE id=? AND status=? AND remind_at_utc=? "
                "AND (station_alias=? OR (? AND station_alias IS NULL))",
                (later.strftime(STAMP), data["id"], data["status"], data["at"], station, adult),
            )
        expect(cursor.rowcount == 1, "conflict")
    return {"ok": True}


def display_command(data, cfg, station, rpc):
    if data["action"] == "ring":
        expect(re.fullmatch("[a-f0-9]{6}", data["color"]))
        expect(re.fullmatch("[1-9][0-9]?|100", data["brightness"]))
        expect(re.fullmatch("[1-9][0-9]{0,2}", data["seconds"]))
        seconds, level = int(data["seconds"]), int(data["brightness"])
        expect(5 <= seconds <= 300)
        if data["effect"] == "sunrise":
            expect(seconds >= 30 and level == 100 and data["color"] == "ff9628")
            return dict(type="sunrise", duration_secs=seconds)
        expect(data["effect"] == "steady")
        rgb = {k: (b * level + 50) // 100 for k,b in zip("rgb",bytes.fromhex(data["color"]))}
        expect(any(rgb.values()))
        return dict(type="led", target="ring", color=rgb, priority="nightlight",
                    ttl_secs=seconds, pulse=False)
    mode, degrees = data["mode"], data["degrees"]
    expect(data["minutes"] in ("1","5","10","15"))
    expect(mode in ("time","weather","temperature"))
    if mode != "temperature":
        expect(degrees == "")
    if mode == "weather":
        weather = rpc(cfg, station, "weather_details", {})
        match = re.match(r"^Температура: (-?[0-9]{1,2})°C(?:\s|$)", weather)
        expect(match is not None, "unconfirmed")
        degrees = match[1]
    if mode != "time":
        expect(re.fullmatch("-?[0-9]{1,2}", degrees) and -60 <= int(degrees) <= 60)
    # The ambient slot waits for an idle display. Empty frames leave the
    # native clock visible until the next automatic weather update.
    return dict(type="clock", text=degrees, show_degree=mode != "time",
                priority="weather", ttl_secs=int(data["minutes"]) * 60)


def handle(data, aliases, path, cfg, policy, rpc=None):
    expect(isinstance(data, dict) and all(isinstance(v,str) for v in data.values()))
    deadline = time.monotonic() + RPC_BUDGET_SECS

    def bounded_rpc(c, s, n, a):
        remaining = deadline - time.monotonic()
        expect(remaining >= MIN_RPC_SECS, "unavailable")
        return call(c, s, n, a, timeout=min(5.0, remaining)) if rpc is None else rpc(c, s, n, a)

    action, station = data.get("action"), data.get("station")
    expect(action in ACTIONS and set(data) == {"action","station",*ACTIONS[action]})
    expect(station in aliases and station in cfg["station_hw_urls"] and station != "all"
           and re.fullmatch("[a-z0-9_-]{1,40}",station))
    if "id" in data:
        expect(re.fullmatch("[1-9][0-9]{0,17}", data["id"]))
    if action == "services":
        return service_states(configured_units(cfg))
    if action in ("ring","clock"):
        cmd = display_command(data, cfg, station, bounded_rpc)
        ack = json.loads(bounded_rpc(cfg, station, "station_control", {"command":cmd,"station":station}))
        expect(isinstance(ack,dict), "unconfirmed")
        if cmd["type"] == "led" and ack.get("pending") is True:
            return dict(ok=False, pending=True)
        expect(ack.get("ok") is True and ack.get("pending",False) is False, "unconfirmed")
        return dict(ok=True)
    if action == "light":
        expect(data["mode"] in ("off","15","30","60"))
        seconds = 0 if data["mode"] == "off" else int(data["mode"]) * 60
        cmd = dict(type="nightlight",enable=seconds>0,duration_secs=seconds)
        ack = json.loads(bounded_rpc(cfg, station, "station_control", {"command":cmd,"station":station}))
        expect(ack.get("ok") is True and ack.get("pending",False) is False, "unconfirmed")
        return {"ok":True}

    with closing(sqlite3.connect(path.as_uri()+"?mode=rw", uri=True, timeout=1)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.set_authorizer(authorize)
        if action in ("complete","snooze","remind","pager_read","feed_set"):
            db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT profile FROM station_profiles WHERE station_alias=?",(station,)).fetchone()
        expect(row and row[0] in ("adult","child"), "unavailable")
        adult = row[0] == "adult"
        if action in ("reminders","remind","complete","snooze"):
            return reminders(db,data,station,adult)
        expect(adult,"forbidden")
        if action in ("feeds","feed_set"):
            return feeds(data,cfg,policy)
        contacts = {c["alias"]:c["display_name"] for c in cfg.get("contacts",[]) if c.get("alias")}
        enabled = pager_enabled(cfg)
        if action == "pager":
            rows = db.execute("SELECT id,sender_name,text,created_at FROM pager_messages "
                              "WHERE status='unread' ORDER BY id LIMIT 100")
            return dict(items=[dict(r) for r in rows], contacts=contacts if enabled else {})
        if action == "pager_read":
            cursor = db.execute("UPDATE pager_messages SET status='read' WHERE id=? AND status='unread'",(data["id"],))
            expect(cursor.rowcount == 1,"conflict")
        elif action == "pager_send":
            expect(enabled and data["recipient"] in contacts,"forbidden")
            result = bounded_rpc(cfg,station,"pager_send",dict(alias=data["recipient"], text=text(data["text"],650)))
            expect(result == "sent","unconfirmed")
        else:
            raise ValueError("invalid")
        return {"ok":True}


def main():
    try:
        line = sys.stdin.buffer.readline(8193)
        expect(len(line) <= 8192 and line.endswith(b"\n"))
        config = tomllib.loads(Path(os.environ["STATION_CONFIG"]).read_text())
        result = handle(json.loads(line), os.environ["STATION_ALIASES"].split(","),
                        Path(os.environ["STATION_DB"]),config,Path(os.environ["STATION_NEWS_POLICY"]))
        out = json.dumps(result,ensure_ascii=False).encode()
        expect(len(out)<=262144,"unavailable")
        return out
    except ValueError as exc:
        if str(exc) in {"invalid","forbidden","conflict","unconfirmed"}:
            return json.dumps({"error":str(exc)}).encode()
    except Exception:
        pass
    return b'{"error":"unavailable"}'


if __name__ == "__main__":
    sys.stdout.buffer.write(main()+b"\n")
