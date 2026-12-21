"""Single-machine project journal. Persist a step before starting another model call."""

import json
import os
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path


class Store:
    def __init__(self, home=None):
        self.home = Path(
            home or os.getenv("CC_HOME", Path.home() / ".contentcreator-ai")
        )
        self.home.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = self.home / "studio.sqlite3"
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, modified REAL NOT NULL, data TEXT NOT NULL)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS files (id TEXT, name TEXT, data BLOB, PRIMARY KEY(id,name))"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS experience(id TEXT PRIMARY KEY,origin TEXT,lang TEXT,code TEXT,rule TEXT,created REAL)"
            )
            conn.execute("""UPDATE projects SET data=json_set(data,'$.state','error','$.error','Процес перервано. Повторіть останній етап.')
                         WHERE json_extract(data,'$.state')='busy'""")

    def put(self, job, files=None):
        job.setdefault("id", uuid.uuid4().hex)
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute(
                "INSERT OR REPLACE INTO projects VALUES (?,?,?)",
                (job["id"], time.time(), json.dumps(job, ensure_ascii=False)),
            )
            if files is not None:
                conn.execute("DELETE FROM files WHERE id=?", (job["id"],))
                conn.executemany(
                    "INSERT INTO files VALUES (?,?,?)",
                    [(job["id"], k, v) for k, v in files.items()],
                )

    def get(self, id):
        with closing(sqlite3.connect(self.db)) as conn:
            row = conn.execute("SELECT data FROM projects WHERE id=?", (id,)).fetchone()
            return json.loads(row[0]) if row else None

    def file(self, id, name):
        with closing(sqlite3.connect(self.db)) as conn:
            row = conn.execute(
                "SELECT data FROM files WHERE id=? AND name=?", (id, name)
            ).fetchone()
            return row[0] if row else None

    def recent(self):
        with closing(sqlite3.connect(self.db)) as conn:
            return [
                dict(id=i, title=t or "MCP · Порівняння", state=s)
                for i, t, s in conn.execute("""SELECT id,json_extract(data,'$.brief.idea'),json_extract(data,'$.state')
                                 FROM projects ORDER BY modified DESC LIMIT 80""")
            ]

    def remember(self, job, code, rule):
        row = (
            uuid.uuid4().hex,
            job["id"],
            job["brief"]["lang"],
            code,
            rule,
            time.time(),
        )
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute("INSERT INTO experience VALUES (?,?,?,?,?,?)", row)
        return row[0]

    def memories(self, lang=None):
        with closing(sqlite3.connect(self.db)) as conn:
            conn.row_factory = sqlite3.Row
            return [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM experience WHERE (? IS NULL OR lang=?) ORDER BY created DESC",
                    (lang, lang),
                )
            ]

    def forget(self, key):
        with closing(sqlite3.connect(self.db)) as conn, conn:
            return bool(
                conn.execute("DELETE FROM experience WHERE id=?", (key,)).rowcount
            )
