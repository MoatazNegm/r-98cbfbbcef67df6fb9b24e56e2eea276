"""Stub of the records module. add_event: one row in the events table (kind and code are short words without
spaces; note is one printable line of at most 400 characters)."""
import sqlite3, time


def connect(path):
    c = sqlite3.connect(path, isolation_level=None)
    c.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, "
              "code TEXT, note TEXT)")
    return c


def add_event(c, kind, s=None, rnd=None, cid=None, agent=None, model=None, effort=None, cd=None, note=None, t=None):
    assert kind and " " not in kind and (cd is None or " " not in cd)
    assert note is None or (1 <= len(note) <= 400 and note.isprintable())
    c.execute("INSERT INTO events (ts, kind, code, note) VALUES (?,?,?,?)", (t or time.time(), kind, cd, note))
