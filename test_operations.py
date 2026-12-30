from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import sqlite3
import stat
import tempfile
import unittest
from unittest.mock import Mock, patch

import operations as ops


class OperationsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"state.db"
        self.policy = Path(temp.name)/"policy.json"
        self.policy.write_text('{"local":{"enabled":true,"adult":false}}')
        self.rpc = Mock(return_value='{"ok":true}')
        self.config = dict(station_hw_urls=dict(a="",b=""),feeds=[dict(name="local",target="private")],
                           contacts=[dict(alias="desk",display_name="Desk")])
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
            CREATE TABLE station_profiles(station_alias TEXT,profile TEXT);
            INSERT INTO station_profiles VALUES ('a','adult'),('b','child');
            CREATE TABLE reminders(id INTEGER PRIMARY KEY AUTOINCREMENT,station_alias TEXT,status TEXT,
                            event_at_utc TEXT,remind_at_utc TEXT,title TEXT,fired_at_utc TEXT,created_at TEXT);
            CREATE TABLE pager_messages(id INTEGER PRIMARY KEY AUTOINCREMENT,status TEXT,text TEXT,
                                        sender_name TEXT,created_at TEXT);
            INSERT INTO pager_messages VALUES(1,'unread','test','demo','0');
            INSERT INTO reminders(id,station_alias,status,remind_at_utc,title) VALUES(1,NULL,'fired','0','shared');
            """)

    def call(self,action,station="a",**params):
        return ops.handle(dict(action=action,station=station,**params),["a","b"],self.path,
                          self.config,self.policy,self.rpc)

    def test_scoped_reminders(self):
        due = (datetime.now(timezone.utc)+timedelta(days=1)).strftime(ops.STAMP)
        self.call("remind","b",title="demo",at=due)
        child = self.call("reminders","b")["items"]
        adult = self.call("reminders")["items"]
        self.assertEqual([x["title"] for x in child],["demo"])
        self.assertEqual([x["title"] for x in adult],["shared"])
        args=dict(id="2",at=due,status="scheduled")
        with self.assertRaises(ValueError):
            self.call("complete","a",**args)
        self.call("snooze","b",minutes="10",**args)
        with self.assertRaises(ValueError):
            self.call("complete","b",**args)
        self.call("complete","a",id="1",status="fired",at="0")
        self.assertFalse(self.call("reminders")["items"])
        with self.assertRaises(ValueError):
            self.call("remind",title="x",at="2000-01-01T10:00:00Z")

    def test_pager(self):
        with patch.dict("os.environ",{"TELEGRAM_BOT_TOKEN":""}):
            self.assertEqual(self.call("pager")["contacts"],{})
            with self.assertRaises(ValueError):
                self.call("pager_send",recipient="desk",text="test")
        with self.assertRaises(ValueError):
            self.call("pager","b")
        with self.assertRaises(ValueError):
            self.call("pager_read","b",id="1")
        self.assertEqual(len(self.call("pager")["items"]),1)
        self.call("pager_read",id="1")
        self.assertFalse(self.call("pager")["items"])
        self.rpc.assert_not_called()
        with patch.dict("os.environ",{"TELEGRAM_BOT_TOKEN":"test"}):
            self.rpc.return_value="sent"
            self.call("pager_send",recipient="desk",text="ok")
            self.assertEqual(self.rpc.call_args.args[2],"pager_send")

    def test_feed_update(self):
        catalog=self.call("feeds")
        self.assertNotIn("private",json.dumps(catalog))
        args=dict(name="local",revision=catalog["revision"],enabled="0",adult="1")
        with self.assertRaises(ValueError):
            self.call("feed_set","b",**args)
        with self.assertRaises(ValueError):
            self.call("feed_set",**args,url="http://localhost")
        self.policy.chmod(0o640)
        updated=self.call("feed_set",**args)
        self.assertEqual(stat.S_IMODE(self.policy.stat().st_mode), 0o640)
        self.assertTrue(updated["feeds"][0]["adult"])
        self.assertFalse(updated["feeds"][0]["enabled"])
        with self.assertRaises(ValueError):
            self.call("feed_set",**args)

    def test_ring(self):
        cmd = dict(brightness="50", color="ff8800", seconds="25", effect="steady")
        for bad in [dict(brightness="0"),dict(color="000000"),dict(effect="sunrise"),dict(seconds="301"),
                    dict(color="#ff0000"),dict(priority="alarm"),dict(effect="other"),dict(seconds="4")]:
            with self.assertRaises(ValueError):
                self.call("ring", **{**cmd, **bad})
        self.rpc.assert_not_called()
        self.assertEqual(self.call("ring","b",**cmd), dict(ok=True))
        self.assertEqual(self.rpc.call_args.args[3], dict(station="b",command=dict(type="led",
            target="ring",priority="nightlight",ttl_secs=25,color=dict(r=128,g=68,b=0),pulse=False)))
        self.call("ring",brightness="100",color="ff9628",seconds="30",effect="sunrise")
        self.assertEqual(self.rpc.call_args.args[3]["command"],dict(type="sunrise",duration_secs=30))
        self.rpc.return_value='{"pending":true,"ok":false}'
        self.assertEqual(self.call("ring",**cmd),dict(ok=False,pending=True))
        self.rpc.return_value='{"ok":false}'
        with self.assertRaisesRegex(ValueError,"unconfirmed"):
            self.call("ring",**cmd)

    def test_weather_uses_ambient_slot(self):
        for mode, value, minutes in [("time","10","1"),("never","","5"),("weather","","0"),
                                      ("temperature","61","10"),("temperature","-4|5","10")]:
            with self.assertRaises(ValueError):
                self.call("clock",mode=mode,degrees=value,minutes=minutes)
        self.rpc.assert_not_called()
        self.call("clock",mode="time",degrees="",minutes="1")
        self.assertEqual(self.rpc.call_args.args[3]["command"],dict(type="clock",priority="weather",
            text="",show_degree=False,ttl_secs=60))
        self.call("clock",mode="temperature",degrees="-5",minutes="5")
        self.assertEqual(self.rpc.call_args.args[3]["command"]["text"],"-5")
        self.rpc.side_effect=["Температура: -14°C (ощущается как -18°C)",'{"ok":true}',"Ошибка"]
        self.call("clock",mode="weather",degrees="",minutes="10")
        self.assertEqual(self.rpc.call_args.args[3]["command"],dict(type="clock",priority="weather",
            text="-14",show_degree=True,ttl_secs=600))
        with self.assertRaisesRegex(ValueError,"unconfirmed"):
            self.call("clock",mode="weather",degrees="",minutes="15")
        self.assertEqual(self.rpc.call_args.args[2],"weather_details")

    def test_light_whitelist(self):
        for cmd in [dict(mode="all"),dict(mode="off",url="bad"),dict(mode="15",station="all")]:
            with self.assertRaises(ValueError):
                self.call("light",**cmd)
        self.rpc.assert_not_called()
        self.call("light","b",mode="30")
        self.assertEqual(self.rpc.call_args.args[3],dict(station="b",command=dict(type="nightlight",enable=True,duration_secs=1800)))
        self.rpc.return_value='{"pending":true,"ok":true}'
        with self.assertRaisesRegex(ValueError,"unconfirmed"):
            self.call("light",mode="off")

    def test_rpc_deadline_budget(self):
        self.rpc.return_value="Температура: -14°C"
        with patch.object(ops.time,"monotonic",side_effect=[0.0,0.0,ops.RPC_BUDGET_SECS]):
            with self.assertRaisesRegex(ValueError,"unavailable"):
                self.call("clock",mode="weather",degrees="",minutes="1")
        self.assertEqual(self.rpc.call_count,1)
        self.assertEqual(self.rpc.call_args.args[2],"weather_details")
        with patch.object(ops.time,"monotonic",side_effect=[0.0,1.8,2.0]):
            with patch.object(ops,"call",side_effect=["Температура: -14°C",'{"ok":true}']) as fake:
                ops.handle(dict(action="clock",station="a",mode="weather",degrees="",minutes="10"),
                           ["a","b"],self.path,self.config,self.policy)
        self.assertEqual(fake.call_count,2)
        self.assertAlmostEqual(fake.call_args_list[0].kwargs["timeout"],4.2)
        self.assertAlmostEqual(fake.call_args_list[1].kwargs["timeout"],4.0)
        with self.assertRaisesRegex(ValueError,"unavailable"):
            ops.call(self.config,"a","station_control",{},timeout=0.1)

    def test_configured_units_and_services(self):
        with patch.dict("os.environ",{},clear=True):
            self.assertEqual(ops.configured_units(dict(self.config)),ops.DEFAULT_UNITS)
            self.assertEqual(ops.configured_units(dict(self.config,panel_units=["a"," b "])),("a","b"))
            for bad in ([],"a",["a","a"],["x"*65],["a","bad/unit"],["--help"]):
                with self.assertRaisesRegex(ValueError,"unavailable"):
                    ops.configured_units(dict(self.config,panel_units=bad))
        with patch.dict("os.environ",{"STATION_UNITS":"a.service, b"}):
            self.assertEqual(ops.configured_units(dict(self.config,panel_units=["nope"])),("a","b"))
        for bad in ("","bad/unit","--help","a,a","a,a.service",",".join(str(i) for i in range(17)),"a,"+"x"*65):
            with patch.dict("os.environ",{"STATION_UNITS":bad}):
                with self.assertRaisesRegex(ValueError,"unavailable"):
                    ops.configured_units(dict(self.config))
        out = Mock(stdout="Id=a.service\nLoadState=loaded\nActiveState=active\n\n"
                       "Id=b.service\nLoadState=loaded\nActiveState=inactive\n")
        with patch.object(ops.subprocess,"run",return_value=out) as run:
            self.assertEqual(ops.service_states(("a","b")),{"services":{"a":"active","b":"inactive"}})
            self.assertEqual(run.call_args.args[0],["/usr/bin/systemctl","show","-p","Id,LoadState,ActiveState",
                                                    "a.service","b.service"])

    def test_pager_enabled_flag(self):
        with patch.dict("os.environ",{"STATION_PAGER_ENABLED":"1"}):
            self.assertEqual(self.call("pager")["contacts"],{"desk":"Desk"})
            self.rpc.return_value="sent"
            self.call("pager_send",recipient="desk",text="ok")
            self.assertEqual(self.rpc.call_args.args[2],"pager_send")
        with patch.dict("os.environ",{"STATION_PAGER_ENABLED":"0","TELEGRAM_BOT_TOKEN":"test"}):
            self.assertEqual(self.call("pager")["contacts"],{})
            with self.assertRaisesRegex(ValueError,"forbidden"):
                self.call("pager_send",recipient="desk",text="ok")
        with patch.dict("os.environ",{"STATION_PAGER_ENABLED":"yes"}):
            with self.assertRaisesRegex(ValueError,"unavailable"):
                self.call("pager")
        with patch.dict("os.environ",{"TELEGRAM_BOT_TOKEN":"test"}):
            disabled=dict(self.config,pager_enabled=False)
            self.assertEqual(ops.handle(dict(action="pager",station="a"),["a","b"],self.path,
                                        disabled,self.policy,self.rpc)["contacts"],{})
            with self.assertRaisesRegex(ValueError,"forbidden"):
                ops.handle(dict(action="pager_send",station="a",recipient="desk",text="ok"),
                           ["a","b"],self.path,disabled,self.policy,self.rpc)
        with patch.dict("os.environ",{"TELEGRAM_BOT_TOKEN":"test"}):
            with self.assertRaisesRegex(ValueError,"unavailable"):
                ops.handle(dict(action="pager",station="a"),["a","b"],self.path,
                           dict(self.config,pager_enabled="0"),self.policy,self.rpc)
