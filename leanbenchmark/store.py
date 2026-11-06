from __future__ import annotations

import json
import os
import sqlite3
import threading
import tempfile
from contextlib import contextmanager
from pathlib import Path

from cryptography.fernet import Fernet

from .domain import Task, now


class Store:
    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / "benchmark.sqlite3"
        self.lock = threading.RLock()
        keypath = root / "secret.key"
        if not keypath.exists():
            try:
                fd = os.open(keypath, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as stream:
                    stream.write(Fernet.generate_key())
            except FileExistsError:
                pass
        self.fernet = Fernet(keypath.read_bytes())
        with self.connect() as db:
            db.executescript("""
              PRAGMA journal_mode=WAL;
              CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK (id=1), body TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, body TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY, body TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, body TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, body TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT NOT NULL,
                kind TEXT NOT NULL, body TEXT NOT NULL);
            """)

    @contextmanager
    def connect(self):
        with self.lock:
            db = sqlite3.connect(self.path, timeout=30)
            try:
                yield db
                db.commit()
            finally:
                db.close()

    def list(self, table: str) -> list[dict]:
        self._table(table)
        with self.connect() as db:
            return [json.loads(r[0]) for r in db.execute(f"SELECT body FROM {table} ORDER BY rowid DESC")]

    def get(self, table: str, key: str) -> dict | None:
        self._table(table)
        with self.connect() as db:
            row = db.execute(f"SELECT body FROM {table} WHERE id=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def put(self, table: str, value: dict):
        self._table(table)
        with self.connect() as db:
            db.execute(f"INSERT INTO {table}(id,body) VALUES (?,?) "
                       "ON CONFLICT(id) DO UPDATE SET body=excluded.body",
                       (value["id"], json.dumps(value, ensure_ascii=False)))
        if table == "tasks":
            self.export_task(value)

    def export_task(self, value: dict):
        from .domain import TIERS
        task = Task.model_validate(value)
        folder = self.root / "Title" / TIERS[task.tier]["directory"]
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (task.id + ".json")
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=folder, delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(value, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            os.replace(temporary, target)
        finally:
            if temporary and temporary.exists():
                temporary.unlink()

    @staticmethod
    def _table(table):
        if table not in {"tasks", "sources", "runs", "jobs"}:
            raise ValueError("Unknown table")

    def event(self, kind: str, body: dict):
        with self.connect() as db:
            db.execute("INSERT INTO events(timestamp,kind,body) VALUES (?,?,?)",
                       (now(), kind, json.dumps(body, ensure_ascii=False)))

    def settings(self, secrets=False) -> dict:
        with self.connect() as db:
            row = db.execute("SELECT body FROM settings WHERE id=1").fetchone()
        data = json.loads(row[0]) if row else {
            "solver": {"base_url": "https://api.openai.com/v1", "model_id": ""},
            "reviewer": {"base_url": "https://api.openai.com/v1", "model_id": ""},
            "daily_enabled": False, "daily_hour_utc": 2, "daily_per_tier": 5, "arxiv_daily_limit": 20,
        }
        for role in ("solver", "reviewer"):
            encrypted = data[role].pop("encrypted_key", None)
            data[role]["has_key"] = bool(encrypted)
            if secrets:
                data[role]["api_key"] = self.fernet.decrypt(encrypted.encode()).decode() if encrypted else ""
        return data

    def save_settings(self, data: dict):
        old = self.settings(secrets=True)
        for role in ("solver", "reviewer"):
            supplied = data[role].pop("api_key", None)
            same_origin = data[role]["base_url"] == old[role]["base_url"]
            key = supplied or (old[role].get("api_key", "") if same_origin else "")
            if key:
                data[role]["encrypted_key"] = self.fernet.encrypt(key.encode()).decode()
        with self.connect() as db:
            db.execute("INSERT INTO settings(id,body) VALUES(1,?) "
                       "ON CONFLICT(id) DO UPDATE SET body=excluded.body", (json.dumps(data),))
        self.event("settings_updated", {"roles": ["solver", "reviewer"]})

    def bootstrap(self, title_dir: Path):
        from .domain import TIERS, digest
        from .bundles import load_bundle

        rows = []
        sources = []
        seen = set()
        existing = {task["id"]: task for task in self.list("tasks")}
        for tier, meta in TIERS.items():
            folder = title_dir / meta["directory"]
            paths = sorted(list(folder.glob("*.json")) + list(folder.glob("*/task.json")))
            for path in paths:
                raw = json.loads(path.read_text(encoding="utf-8-sig"))
                records = raw if isinstance(raw, list) else [raw]
                for record in records:
                    task = Task.model_validate(record)
                    if task.id in seen:
                        raise ValueError(f"Duplicate catalog task ID: {task.id}")
                    seen.add(task.id)
                    if task.tier != tier:
                        raise ValueError(f"Tier-directory mismatch: {path}")
                    data = task.model_dump()
                    if path.name == "task.json":
                        try:
                            source = load_bundle(path.parent, data)
                            sources.append((source["id"], json.dumps(source, ensure_ascii=False)))
                            data["source_id"] = source["id"]
                            data["source_bundle"] = {
                                "directory": path.parent.relative_to(title_dir).as_posix(),
                                "document_count": source["document_count"],
                                "sha256": source["bundle_sha256"], "complete": True,
                            }
                        except ValueError as exc:
                            data["bundle_error"] = str(exc)
                            data["full_eligible"] = False
                    # Shipping metadata is not a live kernel verification.
                    data["catalog_status"] = data["status"]
                    data["catalog_sha256"] = digest(data)
                    data["status"] = "candidate"
                    data["verification"] = None
                    old = existing.get(task.id)
                    untouched = (
                        old is not None and old.get("catalog_status") is not None
                        and old["status"] == "candidate" and not old.get("verification")
                        and not old.get("curation")
                    )
                    if old is None or (untouched and old.get("catalog_sha256") != data["catalog_sha256"]):
                        rows.append((task.id, json.dumps(data, ensure_ascii=False)))
        with self.connect() as db:
            db.executemany("INSERT OR IGNORE INTO sources(id,body) VALUES (?,?)", sources)
            db.executemany("INSERT INTO tasks(id,body) VALUES (?,?) "
                           "ON CONFLICT(id) DO UPDATE SET body=excluded.body", rows)
