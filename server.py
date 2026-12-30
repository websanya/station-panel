"""Private station console. Run behind a TLS reverse proxy, one process."""
import hashlib
import hmac
import http.client
import http.server
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import socketserver
import stat
import threading
import time

ROOT = Path(__file__).resolve().parent
COOKIE = "__Host-station"
SESSION_TTL = 8 * 3600
MAX_THREADS = 12
ACTIONS = {"list", "notify", "search", "ack", "delete", "cancel"}
CONTROLS = {"reminders", "remind", "complete", "snooze", "pager", "pager_read",
            "pager_send", "feeds", "feed_set", "light", "services", "ring", "clock"}
LOGIN_SLOT = threading.BoundedSemaphore(2)
LOG_SLOTS = threading.BoundedSemaphore(3)
SOURCES = ("conversation", "bridge", "hardware", "alice", "media")
CURSOR = re.compile(r"[0-9a-f]{24}\.[0-9]{1,18}")

MODEL_IDS = ("midi", "lite2", "lite", "fiero", "mini", "mini2", "mini3", "mini3pro",
             "station2", "station3", "max", "gen1", "street", "jbl_music", "jbl_portable")
PUBLIC_ASSETS = frozenset({"/styles.css", "/login.js", "/assets/station-mark.webp",
                           "/assets/hero-midi-ceramic.webp", "/assets/hero-midi-dusk.webp"})
PRIVATE_ASSETS = frozenset({"/app.js", "/assets/backdrop-ceramic.webp", "/assets/backdrop-dusk.webp",
                            *(f"/assets/models/{m}.webp" for m in MODEL_IDS)})


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=32768, r=8,
                          p=1, maxmem=67108864, dklen=32).hex()


def config(path):
    info = path.lstat()
    # DynamicUser gets a read ACL on root-owned systemd credentials.
    managed = (path.parent.parent == Path("/run/credentials")
               and info.st_uid == info.st_gid == 0 and stat.S_IMODE(info.st_mode) == 0o440
               and path.parent.lstat().st_mode == stat.S_IFDIR | 0o550
               and path.parent.lstat().st_uid == path.parent.lstat().st_gid == 0)
    if not stat.S_ISREG(info.st_mode) or (info.st_mode & 0o077 and not managed):
        raise ValueError("private config required")
    c = json.loads(path.read_text())
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,250}", c["host"]):
        raise ValueError("invalid hostname")
    if len(bytes.fromhex(c["salt"])) < 16 or len(bytes.fromhex(c["hash"])) != 32:
        raise ValueError("invalid login configuration")
    if not 1 <= len(c["stations"]) <= 64:
        raise ValueError("invalid station list")
    for key, device in c["stations"].items():
        if not re.fullmatch(r"[a-z0-9_-]{1,40}", key) or not device["label"]:
            raise ValueError("invalid station")
        if "wake_word" in device:
            w = device["wake_word"]
            if not isinstance(w, str) or not 1 <= len(w.strip()) <= 24 or re.search(r"[\x00-\x1f\x7f]", w):
                raise ValueError("invalid wake word")
        if "address" in device:
            if not re.fullmatch(r"[a-zA-Z0-9._-]{1,15}", device["interface"]):
                raise ValueError("private interface required")
            ip = ipaddress.IPv4Address(device["address"])
            if not any(ip in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")):
                raise ValueError("private address required")
            if not 1024 <= device["port"] <= 65535 or len(device["bearer"]) < 40:
                raise ValueError("invalid peer")
            if "hardware_port" in device and not 1024 <= device["hardware_port"] <= 65535:
                raise ValueError("invalid hardware port")
    return c


class PeerConnection(http.client.HTTPConnection):
    """Linux only. Never fall back to another interface if the VPN is down."""
    def __init__(self, device, port, timeout):
        self.interface = device["interface"].encode("ascii")
        super().__init__(str(ipaddress.IPv4Address(device["address"])), device[port], timeout=timeout)

    def connect(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(self.timeout)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, self.interface + bytes(1))
            sock.connect((self.host, self.port))
            self.sock = sock
        except BaseException:
            sock.close()
            raise


RELEASES = {
    "cucumber": {"bridge": "0.9.0", "hardware": "0.9.0"},
    "plum": {"bridge": "0.9.0", "hardware": "0.9.0"},
}
KNOWN_MODELS = frozenset((*RELEASES, *MODEL_IDS, "micro", "blackthorn", "yndx-0004", "station-mini2",
                          "bergamot", "pickle", "orion", "yandexstation_2", "tulip-d1", "mango", "mt8167"))
SETTINGS = {"preferences", "set_preferences", "audio_status", "set_volume", "set_output"}


def device_info(info):
    raw = info.get("model")
    if not isinstance(raw, str):
        return {}
    model = raw.lower()
    if model not in RELEASES:
        return {"model": model} if model in KNOWN_MODELS else {}
    result = dict(model=model, releases=RELEASES[model])
    for name in ("active_clock_priority", "active_ring_priority", "uptime_secs"):
        if type(info.get(name)) is int and 0 <= info[name] < 2**53:
            result[name] = info[name]
    result["features"] = dict(clock="active_clock_priority" in result,
                              ring="active_ring_priority" in result and info.get("nightlight_ack") == "rgb-v1"
                              and info.get("panel_ring") == "guarded-v1")
    if type(info.get("audio_playing")) is bool:
        result["audio_playing"] = info["audio_playing"]
    storage = info.get("storage")
    if not isinstance(storage, dict):
        return result
    spaces = {}
    if type(storage.get("same_filesystem")) is bool:
        spaces["same_filesystem"] = storage["same_filesystem"]
    for role in ("executable", "staging"):
        row = storage.get(role)
        if not isinstance(row, dict) or row.get("ok") is not True:
            continue
        space = row.get("space")
        if not isinstance(space, dict) or type(space.get("read_only")) is not bool:
            continue
        if not all(type(space.get(k)) is int and 0 <= space[k] < 2**53 for k in ("available_bytes","total_bytes")):
            continue
        if not 0 <= space["available_bytes"] <= space["total_bytes"] or not space["total_bytes"]:
            continue
        spaces[role] = {k:space[k] for k in ("available_bytes", "total_bytes", "read_only")}
    result["storage"] = spaces
    return result


def valid_preferences(v):
    return (set(v) == {"routing", "detail", "listen", "revision"}
            and all(isinstance(x, str) for x in v.values())
            and v["routing"] in ("auto","llm","yandex")
            and v["detail"] in ("short","normal","full")
            and v["listen"] in ("true","false")
            and bool(re.fullmatch("[0-9a-f]{32}", v["revision"])))


def valid_settings(body):
    action = body["action"]
    fields = {k:v for k,v in body.items() if k != "action"}
    if action in ("preferences","audio_status"):
        return not fields
    if action == "set_preferences":
        return valid_preferences(fields)
    if action == "set_output":
        return set(fields) == {"output"} and fields["output"] in ("speaker","bluetooth")
    return (action == "set_volume" and set(fields) == {"volume"}
            and bool(re.fullmatch(r"0|[1-9][0-9]?|100", fields["volume"])))


def settings(device, command):
    conn = PeerConnection(device, "port", timeout=5)
    try:
        conn.request("POST", "/v1/preferences", json.dumps(command).encode(),
                     {"Authorization": "Bearer " + device["bearer"], "Content-Type": "application/json"})
        res = conn.getresponse()
        if res.status != 200:
            return (res.status if res.status in (400,409,503) else 502), {}
        data = res.read(2049)
        if len(data) > 2048:
            return 502, {}
        v = json.loads(data)
        if not isinstance(v, dict):
            return 502, {}
        if command["action"] in ("preferences","set_preferences"):
            if not valid_preferences(v):
                return 502, {}
        elif (set(v) != {"volume","output"} or v["output"] not in ("", "speaker", "bluetooth")
              or not (v["volume"] is None or type(v["volume"]) is int and 0 <= v["volume"] <= 100)):
            return 502, {}
        return 200, v
    finally:
        conn.close()


def hardware(device):
    if "hardware_port" not in device:
        return {}
    conn = PeerConnection(device, "hardware_port", timeout=1)
    try:
        conn.request("GET", "/status.json")
        res = conn.getresponse()
        if res.status != 200:
            return {}
        info = json.loads(res.read(65536))
        if not isinstance(info, dict) or not isinstance(info.get("build"), str):
            return {}
        light = info.get("nightlight_state")
        return dict(hardware=info["build"][:80], healthy=info.get("status") == "healthy",
                    light=light if light in ("on", "off", "other") else "unknown", **device_info(info))
    except (OSError, ValueError, RecursionError, http.client.HTTPException):
        return {}
    finally:
        conn.close()


def transport(device, command):
    # No redirect following, resolver input, system proxy, or client-selected URL.
    conn = PeerConnection(device, "port", timeout=4)
    try:
        conn.request("POST", "/v1/inbox", json.dumps(command, ensure_ascii=False).encode(),
                     {"Authorization": "Bearer " + device["bearer"], "Content-Type": "application/json"})
        res = conn.getresponse()
        if res.status != 200:
            return (res.status if res.status in (400,409) else 502), {}
        data = res.read(1048577)
        if len(data) > 1048576:
            raise ValueError("oversized response")
        raw = json.loads(data)
        if not isinstance(raw,dict) or not isinstance(raw.get("items"),list) or not isinstance(raw.get("version"),str):
            raise ValueError("invalid response")
        return 200, dict(online=True, available=True, version=raw["version"], items=raw["items"], **hardware(device))
    finally:
        conn.close()


def journal(device, source, cursor):
    conn = PeerConnection(device, "port", timeout=5)
    try:
        conn.request("POST", "/v1/logs", json.dumps(dict(source=source, cursor=cursor)).encode(),
                     {"Authorization": "Bearer " + device["bearer"], "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            return (response.status if response.status in (409, 404, 429) else 502), {}
        data = response.read(786433)
        if len(data) > 786432:
            raise ValueError()
        page = json.loads(data)
        if (not isinstance(page, dict) or page.get("source") != source
                or not isinstance(page.get("rows"), list) or len(page["rows"]) > 120
                or not all(isinstance(row, dict) for row in page["rows"])
                or not isinstance(page.get("next"), str)
                or (page["next"] and not CURSOR.fullmatch(page["next"]))):
            raise ValueError()
        return 200, dict(source=source, rows=page["rows"], next=page["next"])
    finally:
        conn.close()


def profiles(body):
    return local_request(body, "STATION_PROFILE_SOCKET", 16384, 4)


def operate(body):
    return local_request(body, "STATION_OPS_SOCKET", 262144, 7)


def local_request(body, env, limit, timeout):
    path = os.environ.get(env)
    if not path:
        raise OSError()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as peer:
        peer.settimeout(timeout)
        peer.connect(path)
        peer.sendall(json.dumps(body, ensure_ascii=False).encode() + b"\n")
        with peer.makefile("rb") as stream:
            line = stream.readline(limit+1)
        if len(line) > limit or not line.endswith(b"\n"):
            raise ValueError()
        return json.loads(line)


class Sessions:
    def __init__(self, ttl=SESSION_TTL):
        self.ttl, self.d, self.lock = ttl, {}, threading.Lock()

    def new(self):
        t = secrets.token_urlsafe(24)
        with self.lock:
            self.d = {k:v for k,v in self.d.items() if v>time.monotonic()}
            if len(self.d)>=32:
                self.d.pop(next(iter(self.d)))
            self.d[t] = time.monotonic() + self.ttl
        return t

    def ok(self, t):
        with self.lock:
            e = self.d.get(t)
            if e and e > time.monotonic():
                return True
            self.d.pop(t, None)
            return False

    def drop(self, t):
        with self.lock:
            self.d.pop(t, None)


class Panel(http.server.BaseHTTPRequestHandler):
    server_version, sys_version = "panel", ""

    def log_message(self, *a):
        pass

    def send_error(self, code, message=None, explain=None):
        self.close_connection = True
        self.reply(code)

    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def reply(self, status, value=None, *, cookie=None, asset=None):
        data = (ROOT / asset).read_bytes() if asset else json.dumps(value).encode()
        mime = {".css":"text/css", ".js":"text/javascript", ".html":"text/html",
                ".webp":"image/webp"}.get(
            Path(asset).suffix if asset else "", "application/json")
        charset = "" if mime.startswith("image/") else "; charset=utf-8"
        self.send_response(status)
        self.send_header("Content-Type", mime+charset)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if cookie is not None:
            self.send_header("Set-Cookie", f"{COOKIE}={cookie}; Path=/; Max-Age={SESSION_TTL if cookie else 0}; HttpOnly; Secure; SameSite=Strict")
        self.end_headers()
        if getattr(self, "command", "") != "HEAD":
            self.wfile.write(data)

    def session(self):
        for part in self.headers.get("Cookie","").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE and self.server.sessions.ok(v):
                return v
        return None

    def do_GET(self):
        if self.headers.get_all("Host") != [self.server.cfg["host"]]:
            return self.reply(403)
        if self.path in PUBLIC_ASSETS:
            return self.reply(200, asset=self.path[1:])
        if self.path == "/":
            return self.reply(200, asset="index.html" if self.session() else "login.html")
        if not self.session():
            return self.reply(401)
        if self.path in PRIVATE_ASSETS:
            return self.reply(200, asset=self.path[1:])
        return self.reply(404)

    def do_POST(self):
        cfg = self.server.cfg
        expected = {"Host":cfg["host"], "Origin":"https://"+cfg["host"], "Content-Type":"application/json", "X-Panel":"1"}
        if any(self.headers.get_all(k) != [v] for k,v in expected.items()) or self.headers.get("Transfer-Encoding"):
            return self.reply(403)
        session = self.session()
        if not session and self.path != "/login":
            return self.reply(401)
        try:
            if len(self.headers.get_all("Content-Length",[])) != 1:
                return self.reply(400)
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 8192:
                return self.reply(413)
            body = json.loads(self.rfile.read(n).decode())
            json.dumps(body, ensure_ascii=False).encode()  # Reject unpaired surrogates.
            if not isinstance(body,dict) or any(not isinstance(v,str) for v in body.values()):
                return self.reply(400)
        except (ValueError,RecursionError):
            return self.reply(400)
        if self.path == "/login":
            if set(body) != {"password"} or not 1 <= len(body["password"]) <= 256:
                return self.reply(400)
            if not LOGIN_SLOT.acquire(False):
                return self.reply(429)
            try:
                valid = hmac.compare_digest(password_hash(body.get("password",""),cfg["salt"]),cfg["hash"])
            finally:
                LOGIN_SLOT.release()
            if not valid:
                return self.reply(401)
            self.server.sessions.drop(session)
            return self.reply(200,{},cookie=self.server.sessions.new())
        if self.path == "/logout":
            self.server.sessions.drop(session)
            return self.reply(200,{},cookie="")
        if self.path == "/fleet":
            rows = []
            for k,v in cfg["stations"].items():
                row = dict(id=k,label=v["label"],enabled="address" in v)
                if "wake_word" in v:
                    row["wake_word"] = v["wake_word"].strip()
                rows.append(row)
            return self.reply(200,rows)
        if self.path != "/api":
            return self.reply(404)
        if body.get("action") in CONTROLS:
            device = cfg["stations"].get(body.get("station"))
            if not device or "address" not in device:
                return self.reply(400)
            try:
                if body["action"] in ("ring", "clock"):
                    snapshot = self.server.hardware(device)
                    if not snapshot.get("healthy") or not snapshot.get("features",{}).get(body["action"]):
                        return self.reply(503)
                    priority = snapshot.get("active_" + body["action"] + "_priority")
                    if priority is None:
                        return self.reply(503)
                    # Weather is an ambient slot, separate from the active display.
                    allowed = (0,20) if body["action"] == "ring" and body.get("effect") == "steady" else (0,)
                    if priority not in allowed:
                        return self.reply(409)
                result = self.server.operate(body)
                if not isinstance(result,dict):
                    raise ValueError()
                if "error" in result:
                    code = {"invalid":400, "conflict":409, "forbidden":403, "unconfirmed":502}.get(result["error"],503)
                    return self.reply(code)
            except (OSError,ValueError,TypeError,RecursionError):
                return self.reply(503)
            return self.reply(200,result)
        if body.get("action") in ("profiles", "set_profile"):
            listing = body["action"] == "profiles"
            allowed = {k for k, v in cfg["stations"].items() if "address" in v}
            if listing:
                if len(body) != 1:
                    return self.reply(400)
            elif (set(body) != {"action", "station", "profile", "expected", "revision"}
                  or body["station"] not in allowed
                  or {body["profile"], body["expected"]} != {"adult", "child"}
                  or not re.fullmatch(r"[0-9T:Z.+-]{1,64}", body["revision"])):
                return self.reply(400)
            try:
                result = self.server.profiles(body)
                if result.get("error") == "conflict":
                    return self.reply(409)
                rows = result["profiles"]
                keys = allowed if listing else {body["station"]}
                safe = {key: dict(profile=rows[key]["profile"], revision=rows[key]["revision"])
                        for key in keys if key in rows and rows[key]["profile"] in ("adult", "child")
                        and re.fullmatch(r"[0-9T:Z.+-]{1,64}", rows[key]["revision"])}
                if not listing and safe[body["station"]]["profile"] != body["profile"]:
                    raise ValueError()
            except (OSError, KeyError, ValueError, TypeError, AttributeError, RecursionError):
                return self.reply(503)
            return self.reply(200, {"profiles": safe})
        device = cfg["stations"].get(body.pop("station",""))
        action = body.get("action")
        if action in SETTINGS:
            if not device or "address" not in device or not valid_settings(body):
                return self.reply(400)
            try:
                code, result = self.server.settings(device, body)
            except (OSError,ValueError,TypeError,RecursionError,http.client.HTTPException):
                return self.reply(502)
            return self.reply(code,result)
        if action == "logs":
            if (not device or "address" not in device or set(body) != {"action", "source", "cursor"}
                    or body["source"] not in SOURCES or (body["cursor"] and not CURSOR.fullmatch(body["cursor"]))):
                return self.reply(400)
            if not LOG_SLOTS.acquire(False):
                return self.reply(429)
            try:
                code, page = self.server.journal(device, body["source"], body["cursor"])
            except (OSError, ValueError, RecursionError, http.client.HTTPException):
                return self.reply(502)
            finally:
                LOG_SLOTS.release()
            return self.reply(code, page)
        if not device or "address" not in device or action not in ACTIONS:
            return self.reply(400)
        fields = {"action"}
        if action!="list":
            fields.add("id")
            if not re.fullmatch("[a-f0-9]{32}",body.get("id","")):
                return self.reply(400)
        if action in ("notify","search"):
            fields.add("text")
            if not 0 < len(body.get("text","").strip()) <= 650:
                return self.reply(400)
        if set(body)!=fields:
            return self.reply(400)
        try:
            code,data = self.server.transport(device,body)
        except (OSError,http.client.HTTPException,ValueError,RecursionError):
            return self.reply(502)
        return self.reply(code,data)


class PanelServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = allow_reuse_address = True

    def __init__(self, addr, handler, cfg):
        super().__init__(addr, handler)
        self.sessions = Sessions()
        self.cfg = cfg
        self.transport = transport
        self.settings = settings
        self.hardware = hardware
        self.profiles = profiles
        self.journal = journal
        self.operate = operate
        self._slots = threading.BoundedSemaphore(MAX_THREADS)

    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):
            request.close()
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()

    def handle_error(self, request, client_address):
        # Never pass request contents to the reverse proxy or its logs.
        pass


if __name__ == "__main__":
    cfg = config(Path(os.environ["CREDENTIALS_DIRECTORY"]) / "panel.json")
    with PanelServer(("127.0.0.1", cfg["port"]), Panel, cfg) as server:
        server.serve_forever()
