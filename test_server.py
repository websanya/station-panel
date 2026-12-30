import http.client
import json
import os
from pathlib import Path
import runpy
import secrets
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import server


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp_built = []
        for name in ("app.js", "login.js", "styles.css"):
            path = server.ROOT / name
            if not path.exists():
                path.write_bytes(b"/* test */\n")
                cls._temp_built.append(path)
        cls.password = secrets.token_urlsafe(27)
        salt = secrets.token_hex(16)
        cfg = dict(host="panel.example", salt=salt, hash=server.password_hash(cls.password, salt),
                   stations={"a": dict(label="One", address="192.168.1.2", bearer=secrets.token_urlsafe(36)),
                             "b": dict(label="Two")})
        cls.http = server.PanelServer(("127.0.0.1", 0), server.Panel, cfg)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        for path in cls._temp_built:
            path.unlink(missing_ok=True)

    def setUp(self):
        self.http.transport = Mock(return_value=(200, {"items": []}))
        self.http.profiles = Mock(return_value={"profiles":{"a":{"profile":"adult","revision":"1"},
                                                            "b":{"profile":"child","revision":"2"}}})
        self.http.journal = Mock(return_value=(200, {"rows":[], "source":"conversation", "next":""}))
        self.cookie = ""

    def call(self, path, body=None, headers=None, status=200):
        h = {"Host": "panel.example", "Origin": "https://panel.example", "X-Panel": "1",
             "Content-Type": "application/json", "Cookie": self.cookie}
        h.update(headers or {})
        c = http.client.HTTPConnection(*self.http.server_address, timeout=5)
        try:
            c.request("GET" if body is None else "POST", path,
                      None if body is None else json.dumps(body).encode(), h)
            r = c.getresponse()
            data = r.read()
            self.assertEqual(status, r.status)
            self.assertEqual("no-store", r.getheader("Cache-Control"))
            if path == "/login" and r.status == 200:
                cookie = r.getheader("Set-Cookie")
                for attr in ("Secure", "HttpOnly", "SameSite=Strict", "Path=/"):
                    self.assertIn(attr, cookie)
                self.cookie = cookie.split(";")[0]
            return data
        finally:
            c.close()

    def login(self):
        self.call("/login", {"password": self.password})

    def test_service_entrypoint_settings(self):
        # Exercise the actual __main__ namespace. The demo installs its own
        # transport and would mask an overwritten settings handler.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "panel.json"
            device = dict(self.http.cfg["stations"]["a"], port=18121, interface="wg-test")
            path.write_text(json.dumps(dict(self.http.cfg, port=0, stations={"a":device})))
            path.chmod(0o600)
            def serve(http):
                self.assertEqual(http.cfg["port"], 0)
                self.assertTrue(callable(http.settings))
                with patch.dict(http.settings.__globals__, PeerConnection=Mock()):
                    peer = http.settings.__globals__["PeerConnection"]
                    response = peer.return_value.getresponse.return_value
                    response.status = 200
                    response.read.return_value = b'{"volume":27,"output":""}'
                    self.assertEqual(http.settings(http.cfg["stations"]["a"], dict(action="audio_status")),
                                     (200, dict(volume=27, output="")))
                    self.assertEqual(peer.return_value.request.call_args.args[:2], ("POST","/v1/preferences"))
            with patch.dict(os.environ, CREDENTIALS_DIRECTORY=tmp), patch.object(
                    server.http.server.HTTPServer, "serve_forever", autospec=True, side_effect=serve) as entry:
                runpy.run_path(server.__file__, run_name="__main__")
                entry.assert_called_once()

    def test_gate(self):
        self.assertIn(b'login.js', self.call("/"))
        self.call("/app.js", status=401)
        self.call("/fleet", {}, status=401)
        self.call("/api", {"station": "a", "action": "list"}, status=401)
        self.call("/login", {"password": "invalid"}, status=401)
        self.call("/login", {"password": chr(0xd800)}, status=400)
        self.login()
        self.assertIn(b'app.js', self.call("/"))
        self.call("/app.js")
        rows = json.loads(self.call("/fleet", {}))
        self.assertEqual(rows, [{"id": "a", "label": "One", "enabled": True},
                                {"id": "b", "label": "Two", "enabled": False}])
        self.call("/logout", {})
        self.call("/fleet", {}, status=401)
        self.http.transport.assert_not_called()

    def test_assets(self):
        def fetch(path):
            c = http.client.HTTPConnection(*self.http.server_address, timeout=5)
            try:
                c.request("GET", path, headers={"Host": "panel.example", "Cookie": self.cookie})
                r = c.getresponse()
                return r.status, r.getheader("Content-Type"), r.getheader("Cache-Control"), r.read()
            finally:
                c.close()

        body = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 8
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, "ROOT", Path(tmp)):
            assets = Path(tmp) / "assets"
            (assets / "models").mkdir(parents=True)
            for name in ("station-mark.webp", "hero-midi-ceramic.webp", "hero-midi-dusk.webp",
                         "backdrop-dusk.webp", "models/midi.webp"):
                (assets / name).write_bytes(body)
            for path in ("/assets/station-mark.webp", "/assets/hero-midi-ceramic.webp",
                         "/assets/hero-midi-dusk.webp"):
                status, mime, cache, data = fetch(path)
                self.assertEqual(200, status)
                self.assertEqual("image/webp", mime)
                self.assertEqual("no-store", cache)
                self.assertTrue(data.startswith(b"RIFF"))
                self.assertEqual(b"WEBP", data[8:12])
            for path in ("/assets/models/midi.webp", "/assets/backdrop-dusk.webp"):
                self.assertEqual(401, fetch(path)[0])
            self.login()
            for path in ("/assets/models/midi.webp", "/assets/backdrop-dusk.webp"):
                status, mime, cache, data = fetch(path)
                self.assertEqual(200, status)
                self.assertEqual("image/webp", mime)
                self.assertEqual("no-store", cache)
                self.assertEqual(b"WEBP", data[8:12])
            for path in ("/assets/../server.py", "/assets/models/unknown.webp"):
                self.assertEqual(404, fetch(path)[0])

    def test_actions(self):
        self.login()
        cmd = {"station": "a", "action": "list"}
        for headers in ({"Host": "other.example"}, {"Origin": "null"}, {"X-Panel": "0"},
                        {"Content-Type": "text/plain"}):
            self.call("/api", cmd, headers, 403)
        for override in ({"station": "b"}, {"address": "localhost"}, {"action": "other"},
                         {"action": "ack"}, {"action": "notify", "id": "f"*32, "text": " "}):
            self.call("/api", {**cmd, **override}, status=400)
        self.http.transport.assert_not_called()
        self.call("/api", cmd)
        self.http.transport.assert_called_once_with(self.http.cfg["stations"]["a"], {"action": "list"})
        self.http.transport.side_effect = TimeoutError()
        self.call("/api", cmd, status=502)

    def test_control_access(self):
        cmd = dict(station="a",action="light",mode="off")
        self.http.operate = Mock(return_value={"ok":True})
        self.call("/api",cmd,status=401)
        self.login()
        self.call("/api",cmd,headers={"Origin":"null"},status=403)
        self.call("/api",dict(cmd,station="b"),status=400)
        self.http.operate.assert_not_called()
        self.call("/api",cmd)
        self.http.operate.assert_called_once_with(cmd)
        self.http.operate.return_value={"error":"conflict"}
        self.call("/api",cmd,status=409)

    def test_profiles_and_journal(self):
        switch = dict(station="a",action="set_profile",profile="child",expected="adult",revision="1")
        query = dict(station="a", action="logs", source="conversation", cursor="")
        for body in (switch,query,dict(action="profiles")):
            self.call("/api",body,status=401)
        self.login()
        for cmd in (switch,query):
            self.call("/api",cmd,headers={"Origin":"https://other.example"},status=403)
            self.call("/api",dict(cmd,station="b"),status=400)
            self.call("/api",dict(cmd,path="/etc/passwd"),status=400)
        self.call("/api",dict(query,source="../../x"),status=400)
        self.call("/api",dict(query,cursor="-1"),status=400)
        self.call("/api",dict(switch,profile="staff"),status=400)
        self.http.profiles.assert_not_called()
        self.http.journal.assert_not_called()
        self.assertEqual(list(json.loads(self.call("/api",{"action":"profiles"}))["profiles"]), ["a"])
        self.call("/api",query)
        self.http.journal.assert_called_once_with(self.http.cfg["stations"]["a"],"conversation","")
        self.http.profiles.return_value = {"error":"conflict"}
        self.call("/api",switch,status=409)
        self.http.profiles.return_value = {"profiles":{"a":{"profile":"child","revision":"2"}}}
        self.call("/api",switch)
        self.http.profiles.side_effect = OSError()
        self.call("/api",switch,status=503)
        self.http.transport.assert_not_called()

    def test_station_preferences(self):
        base=dict(station="a",action="set_preferences",routing="llm",detail="full",listen="false",revision="a"*32)
        with patch.object(self.http,"settings",return_value=(200,{})) as send:
            self.call("/api",base,status=401)
            self.login()
            self.call("/api",base,headers={"Origin":"null"},status=403)
            for bad in [dict(station="b"),dict(url="invalid"),dict(detail="unknown"),dict(revision=""),
                        dict(routing="external"),dict(listen=True),dict(listen="on")]:
                self.call("/api",dict(base,**bad),status=400)
            for cmd in [dict(action="set_volume",volume="101"),dict(action="set_volume",volume="0;1"),
                        dict(action="set_output",output="headset"),dict(action="audio_status",address="other")]:
                self.call("/api",dict(cmd,station="a"),status=400)
            send.assert_not_called()
            self.call("/api",base)
            send.assert_called_once_with(self.http.cfg["stations"]["a"],{k:v for k,v in base.items() if k!="station"})
            send.return_value=(409,{})
            self.call("/api",base,status=409)

    def test_audio_response_shape(self):
        peer=self.http.cfg["stations"]["a"]
        with patch.object(server,"PeerConnection") as ctor:
            conn=ctor.return_value
            res=conn.getresponse.return_value
            res.status=200
            cmd=dict(action="audio_status")
            for raw in [dict(volume=True,output=""),dict(volume=45,output="speaker",mac="private"),
                        dict(volume=101,output="speaker"),dict(volume=None,output="other")]:
                res.read.return_value=json.dumps(raw).encode()
                self.assertEqual(server.settings(peer,cmd),(502,{}))
            res.read.return_value=b'{"volume":null,"output":""}'
            self.assertEqual(server.settings(peer,cmd),(200,dict(volume=None,output="")))
            self.assertEqual(conn.request.call_args.args[:2],("POST","/v1/preferences"))

    def test_snapshot_and_priority(self):
        volume=dict(ok=True,space=dict(total_bytes=30,available_bytes=28,read_only=True,device="private"))
        info=dict(model="plum",nightlight_ack="rgb-v1",active_ring_priority=0,active_clock_priority=0,
                  storage=dict(executable=volume,staging=dict(ok=False),same_filesystem=True),location=dict(lat=1))
        self.assertFalse(server.device_info(info)["features"]["ring"])
        snapshot=server.device_info(dict(info,panel_ring="guarded-v1"))
        self.assertEqual(snapshot["storage"],dict(same_filesystem=True,
                         executable=dict(total_bytes=30,available_bytes=28,read_only=True)))
        self.assertNotIn("location",snapshot)
        self.assertEqual(snapshot["releases"]["hardware"],"0.9.0")
        self.assertFalse(server.device_info(dict(model="plum"))["features"]["clock"])
        cmd=dict(station="a",action="ring",color="ffaabb",brightness="10",effect="steady",seconds="20")
        with patch.object(self.http,"hardware",return_value=snapshot) as hardware, patch.object(self.http,"operate",return_value={"ok":True}) as send:
            self.call("/api",cmd,status=401)
            hardware.assert_not_called()
            self.login()
            self.call("/api",cmd,status=503)
            snapshot.update(healthy=True,active_ring_priority=100)
            self.call("/api",cmd,status=409)
            snapshot.update(active_ring_priority=20)
            self.call("/api",dict(cmd,effect="sunrise",seconds="30",color="ff9628",brightness="100"),status=409)
            snapshot.update(active_clock_priority=100)
            self.call("/api",dict(station="a",action="clock",mode="time",minutes="1",degrees=""),status=409)
            send.assert_not_called()
            self.call("/api",cmd)
            send.assert_called_once_with(cmd)

    def test_optional_health(self):
        peer = dict(address="192.168.1.2", hardware_port=18120)
        with patch.object(server, "PeerConnection") as ctor:
            res = ctor.return_value.getresponse.return_value
            res.status = 200
            res.read.return_value = b'{"build":"1","status":"healthy","nightlight_state":"off","private":1}'
            self.assertEqual(server.hardware(peer), dict(hardware="1", healthy=True, light="off"))
            res.read.side_effect = TimeoutError()
            self.assertEqual(server.hardware(peer), {})

    def test_expired(self):
        sessions = server.Sessions(ttl=0)
        self.assertFalse(sessions.ok(sessions.new()))

    def test_head_has_csp_and_empty_body(self):
        conn = http.client.HTTPConnection(*self.http.server_address, timeout=5)
        try:
            conn.request("HEAD", "/", headers={"Host": "panel.example"})
            res = conn.getresponse()
            body = res.read()
        finally:
            conn.close()
        self.assertEqual(res.status, 501)
        self.assertIn("default-src 'none'", res.getheader("Content-Security-Policy", ""))
        self.assertEqual(body, b"")

    def test_known_model_codename_only(self):
        self.assertEqual(server.device_info({"model":"bergamot","nightlight_ack":"rgb-v1",
                                             "active_ring_priority":0}),{"model":"bergamot"})
        self.assertEqual(server.device_info({"model":"BERGAMOT"}),{"model":"bergamot"})
        self.assertEqual(server.device_info({"model":"not-a-model"}),{})
        self.assertEqual(server.device_info({"model":7}),{})

    def test_wake_word_validation_and_fleet(self):
        salt = secrets.token_hex(16)
        digest = server.password_hash(self.password, salt)
        def parsed(stations):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"panel.json"
                path.write_text(json.dumps(dict(host="panel.example",port=8080,salt=salt,
                                                hash=digest,stations=stations)))
                path.chmod(0o600)
                return server.config(path)
        peer = dict(label="One",address="192.168.1.2",interface="wg-test",port=18121,
                    hardware_port=18120,bearer=secrets.token_urlsafe(36))
        self.assertEqual(parsed(dict(a=dict(peer,wake_word=" Алиса ")))["stations"]["a"]["wake_word"]," Алиса ")
        for bad in ("","x"*25,"bad\nword",123):
            with self.assertRaises(ValueError):
                parsed(dict(a=dict(peer,wake_word=bad)))
        self.login()
        with patch.object(self.http,"cfg",dict(self.http.cfg,stations=dict(
                a=dict(self.http.cfg["stations"]["a"],wake_word="  Яндекс  "),
                b=dict(label="Two")))):
            self.assertEqual(json.loads(self.call("/fleet",{})),
                             [{"id":"a","label":"One","enabled":True,"wake_word":"Яндекс"},
                              {"id":"b","label":"Two","enabled":False}])


if __name__ == "__main__":
    unittest.main()
