"""Loopback-only UI fixture. No configuration files, device connections or external searches."""
from copy import deepcopy
import secrets
import threading
import time

import server


class DemoPanel(server.Panel):
    def do_POST(self):
        # Only the local browser fixture is served over HTTP.
        host = self.server.cfg["host"]
        if self.headers.get_all("Origin") != ["http://" + host]:
            return self.reply(403)
        self.headers.replace_header("Origin", "https://" + host)
        return super().do_POST()


def example(n, text, state="ready", *, read=False, result=None):
    return dict(id=f"{n:032x}", created=int(time.time()) - n * 1800,
                kind="search" if result or state != "ready" else "notify",
                text=text, state=state, read=read, result=result)


class DemoTransport:
    def __init__(self):
        self.lock = threading.Lock()
        self.reminders = {name:[] for name in ("midi","lite2","office","offline")}
        self.pager = [dict(id=1,sender_name="Кабинет",text="Закрыли окно",created_at="2026-01-17T14:40:00Z")]
        self.feeds = [dict(name="Городские новости",rubric="main",adult=False,enabled=True)]
        self.light = {}
        self.voice = {k:dict(routing="auto",detail="normal",listen="true",revision="0"*32) for k in ("midi","lite2")}
        self.audio = dict(midi=dict(volume=28,output="speaker"),lite2=dict(volume=36,output=""))
        self.settings = {key: dict(profile="adult", revision="1") for key in ("midi", "lite2", "office", "offline")}
        self.queues = {
            "midi": [
                example(1, "Не забудьте взять билеты на концерт."),
                example(2, "Когда открывается музей?", result="По субботам музей открыт с 10:00 до 19:00."),
                example(3, "Найди афишу на выходные", "running"),
                example(5, "Растения уже полили.", read=True),
            ],
            "lite2": [],
            "office": [example(4, "Расписание поездов", "failed")],
        }

    def __call__(self, device, command):
        key = device["key"]
        if key == "offline":
            raise OSError("demo")
        with self.lock:
            items = self.queues[key]
            action, uid = command["action"], command.get("id")
            item = next((it for it in items if it["id"] == uid), None)
            if action in ("notify", "search"):
                if command["text"] == "[409]" or len(items) >= 32:
                    return 409, {}
                if not item:
                    items.insert(0, dict(id=uid, created=int(time.time()), kind=action,
                                         text=command["text"], read=False,
                                         state="queued" if action == "search" else "ready"))
            elif action != "list":
                if not item:
                    return 400, {}
                if action == "ack":
                    item["read"] = True
                elif action == "cancel":
                    item.update(state="canceled", read=True)
                elif action == "delete":
                    items.remove(item)
            data = dict(online=True, available=True, version="0.8.2-station" if key=="office" else "0.9.0-station", items=deepcopy(items))
            if key != "office":
                data.update(self.hardware(device))
            return 200, data

    def hardware(self, device):
        key = device["key"]
        if key not in self.voice:
            return {}
        area = dict(ok=True, space=dict(available_bytes=2147483648,total_bytes=5368709120,read_only=False))
        info = server.device_info(dict(model="cucumber" if key=="midi" else "plum",nightlight_ack="rgb-v1",
            active_clock_priority=0,active_ring_priority=0,panel_ring="guarded-v1" if key=="midi" else "",
            storage=dict(same_filesystem=True,executable=area,staging=area)))
        return dict(hardware="0.9.0-station" if key=="midi" else "0.8.1",healthy=True,light=self.light.get(key,"off"),**info)

    def preferences_call(self, device, body):
        key, action = device["key"], body["action"]
        if key not in self.voice:
            return 503, {}
        with self.lock:
            if action in ("preferences","set_preferences"):
                voice = self.voice[key]
                if action == "set_preferences":
                    if voice["revision"] != body["revision"]:
                        return 409, {}
                    voice.update(routing=body["routing"],detail=body["detail"],listen=body["listen"],revision=secrets.token_hex(16))
                return 200, voice.copy()
            audio = self.audio[key]
            if action=="set_volume":
                audio["volume"] = int(body["volume"])
            if action=="set_output":
                if not audio["output"]:
                    return 503, {}
                audio["output"] = body["output"]
            return 200, audio.copy()

    def operate(self, body):
        station, action = body["station"], body["action"]
        with self.lock:
            items = self.reminders[station]
            if action == "services":
                return dict(services={"station-panel":"active","tonearm":"active","tg-mtproto-rss":"inactive"})
            if action in ("ring","clock"):
                import operations
                try:
                    operations.display_command(body,{},station,lambda *_:"Температура: -14°C")
                except (KeyError,ValueError):
                    return dict(error="invalid")
                return dict(ok=True)
            if action == "light":
                self.light[station] = "off" if body["mode"]=="off" else "on"
            if action == "reminders":
                return dict(items=deepcopy(items))
            if action == "remind":
                items.append(dict(id=time.time_ns()//1000, title=body["title"],at=body["at"],status="scheduled"))
            if action in ("complete","snooze"):
                item = next(i for i in items if str(i["id"]) == body["id"])
                if action == "complete":
                    items.remove(item)
                else:
                    item["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime(time.time()+60*int(body["minutes"])))
            if action == "pager":
                return dict(items=deepcopy(self.pager),contacts={"office":"Кабинет"})
            if action == "pager_read":
                self.pager.clear()
            if action in ("feed_set","feeds"):
                if action == "feed_set":
                    self.feeds[0].update(adult=body["adult"]=="1", enabled=body["enabled"]=="1")
                return dict(feeds=deepcopy(self.feeds),revision="demo")
            return dict(ok=True)

    def profiles(self, body):
        with self.lock:
            if body["action"] == "set_profile":
                item = self.settings[body["station"]]
                if item != dict(profile=body["expected"], revision=body["revision"]):
                    return {"error": "conflict"}
                item.update(profile=body["profile"], revision=str(int(item["revision"]) + 1))
            return dict(profiles=deepcopy(self.settings))

    def journal(self, device, source, cursor):
        if device["key"] == "offline":
            raise OSError()
        row = dict(time="2026-01-17T14:40:00.001Z", session="demo", request="demo-" + device["key"])
        if source == "conversation":
            # Reverse file order. A page may start with only textless service requests.
            if not cursor:
                empty = dict(row, request="empty")
                rows = [dict(empty, event=name) for name in ("playback", "response", "cloud_response", "request")]
                return 200, dict(source=source, rows=rows, next="1"*24 + ".42")
            if cursor.endswith(".42"):
                return 200, dict(source=source, rows=[
                    dict(row, event="playback", playback="ended", elapsed_ms=3520),
                    dict(row, event="response", text="Музей открыт до семи вечера.", route="llm",
                         elapsed_ms=1420, delivered=True),
                    dict(row, event="cloud_response", text="Черновик", delivered=False),
                    dict(row, event="route", route="llm"),
                    dict(row, event="timing",phase="routing",reason="conversation",duration_ms=8),
                    dict(row, event="timing",phase="model",duration_ms=910),
                    dict(row, event="timing",phase="synthesis",duration_ms=220),
                    dict(row, event="timing",phase="audio",duration_ms=1600),
                    dict(row, event="transcript", text="До которого часа открыт музей?", elapsed_ms=502),
                    dict(row, event="request", kind="VoiceInput"),
                    dict(row, request="old", event="response", route="yandex", delivered=True)
                ], next="1"*24 + ".7")
            return 200, dict(source=source, rows=[
                dict(row,request="old",event="media_state",kind="Playing",reason="a"*32),
                dict(row, request="old", event="transcript", text="Какая погода?"),
                dict(row, request="old", event="request", kind="VoiceInput"),
                dict(row, request="song", time="2026-01-17T14:39:42Z",event="response",route="external_media",delivered=True,elapsed_ms=1210),
                dict(row, request="song", time="2026-01-17T14:39:42Z",event="media",kind="audio_play",text="Вечерний джаз",reason="a"*32,delivered=True),
                dict(row, request="song", time="2026-01-17T14:39:41Z",event="request",text="Включи джаз",kind="VoiceInput"),
                dict(row, request="failure", time="2026-01-17T14:35:12Z",event="playback",playback="error",error_class="timeout",route="yandex"),
                dict(row, request="failure", time="2026-01-17T14:35:00Z",event="request",text="Который час?",kind="VoiceInput")
            ], next="")
        cases = {
            "bridge": [dict(row, msg="voice_web_search", level="INFO", completed=True, elapsed_ms=930),
                       dict(row, msg="ws_read_closed", level="WARN", error_class="timeout")],
            "hardware": [dict(row, level="INFO", message="station-hw listening")],
            "alice": [dict(row, event="onAliceStateChanged", state="IDLE")],
            "media": [dict(row, event="onPlayerStateChanged", state="STOPPED")],
        }
        return 200, dict(source=source, rows=cases[source], next="")


if __name__ == "__main__":
    salt = secrets.token_hex(16)
    labels = dict(midi="Миди", lite2="Лайт 2", office="Кабинет", offline="Кухня")
    devices = {k: dict(label=v, key=k, address=None) for k, v in labels.items()}
    devices["spare"] = dict(label="Запасная")
    devices["lite2"]["wake_word"] = "Яндекс"
    cfg = dict(salt=salt, hash=server.password_hash("demo", salt), stations=devices)
    with server.PanelServer(("127.0.0.1", 0), DemoPanel, cfg) as http:
        cfg["host"] = "127.0.0.1:" + str(http.server_port)
        http.transport = DemoTransport()
        http.settings = http.transport.preferences_call
        http.hardware = http.transport.hardware
        http.operate = http.transport.operate
        http.profiles = http.transport.profiles
        http.journal = http.transport.journal
        print("http://" + cfg["host"], flush=True)
        http.serve_forever()
