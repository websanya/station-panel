from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from profiles import handle


class ProfilesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "state.db"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE station_profiles(station_alias TEXT PRIMARY KEY,profile TEXT,updated_at TEXT)")
            db.executemany("INSERT INTO station_profiles VALUES(?,?,?)",
                           [("a","adult","1"),("b","adult","2"),("private","child","3")])
        self.allowed = ["a","b","missing"]

    def call(self, **kw):
        return handle(kw, self.allowed, self.path)

    def test_scoped_compare_and_set(self):
        change = dict(action="set_profile", station="a", profile="child", expected="adult", revision="1")
        self.assertEqual(self.call(**{**change, "station":"private"})["error"],"invalid")
        self.assertEqual(self.call(**{**change, "station":"missing"})["error"],"conflict")
        self.assertEqual(self.call(**{**change, "profile":"custom"})["error"],"invalid")
        result = self.call(**change)["profiles"]["a"]
        self.assertEqual(result["profile"],"child")
        self.assertEqual(self.call(**change)["error"],"conflict")
        self.assertEqual(self.call(action="profiles")["profiles"],
                         {"a":result,"b":dict(profile="adult",revision="2")})
        self.assertEqual(self.call(action="set_profile", station="a", profile="adult", expected="child",
                                   revision=result["revision"])["profiles"]["a"]["profile"],"adult")
        self.assertEqual(self.call(**change)["error"],"conflict")

    def test_no_database_creation(self):
        self.path = self.path.with_name("missing.db")
        with self.assertRaises(sqlite3.OperationalError):
            self.call(action="profiles")
        self.assertFalse(self.path.exists())
