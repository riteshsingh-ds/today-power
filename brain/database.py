"""SQLite persistence: users, answered-question log (no-repeat), exam/daily attempts, leaderboards."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from . import config


class DatabaseError(RuntimeError):
    """Safe-to-display wrapper around sqlite3 errors."""


@dataclass(frozen=True)
class User:
    id: int
    email: str
    name: str


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    email       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name        TEXT NOT NULL,
    pw_hash     TEXT,
    pw_salt     TEXT,
    google      INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    last_login  TEXT
);
CREATE TABLE IF NOT EXISTS question_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    qid         TEXT NOT NULL,
    subject     TEXT NOT NULL,
    topic       TEXT NOT NULL,
    difficulty  TEXT NOT NULL,
    mode        TEXT NOT NULL,
    correct     INTEGER NOT NULL,
    answered    INTEGER NOT NULL DEFAULT 1,
    at          TEXT NOT NULL,
    UNIQUE (user_id, qid)
);
CREATE TABLE IF NOT EXISTS attempts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mode            TEXT NOT NULL CHECK (mode IN ('exam', 'daily')),
    subject         TEXT NOT NULL,
    total           INTEGER NOT NULL,
    correct         INTEGER NOT NULL,
    percent         REAL NOT NULL,
    passed          INTEGER NOT NULL DEFAULT 0,
    grade           TEXT NOT NULL DEFAULT '',
    started_at      TEXT NOT NULL,
    finished_at     TEXT NOT NULL,
    duration_sec    INTEGER NOT NULL,
    challenge_date  TEXT,
    details         TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS login_failures (
    email TEXT NOT NULL COLLATE NOCASE,
    at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_qlog_user ON question_log (user_id, subject);
CREATE INDEX IF NOT EXISTS idx_attempts_user ON attempts (user_id, mode, subject);
CREATE INDEX IF NOT EXISTS idx_attempts_daily ON attempts (mode, challenge_date, percent DESC);
CREATE INDEX IF NOT EXISTS idx_fail_email ON login_failures (email, at);
"""

_XP_SQL = ("SUM(CASE WHEN correct = 1 THEN CASE difficulty WHEN 'Easy' THEN {e} WHEN 'Medium' THEN {m} ELSE {h} END ELSE 0 END)"
           .format(e=config.XP_PER_CORRECT["Easy"], m=config.XP_PER_CORRECT["Medium"], h=config.XP_PER_CORRECT["Hard"]))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: str | Path = config.DB_PATH) -> None:
        self.path = Path(path)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise DatabaseError(f"Cannot create the data folder {self.path.parent}: {exc}") from exc
        with self.connect() as conn:
            try:
                conn.execute("PRAGMA journal_mode = WAL")
            except sqlite3.Error:
                pass
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        try:
            conn = sqlite3.connect(self.path, timeout=15)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Could not open the database: {exc}") from exc
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Database error: {exc}") from exc
        finally:
            conn.close()

    # ------------------------------------------------------------------ users
    @staticmethod
    def _user(row) -> User:
        return User(row["id"], row["email"], row["name"])

    def create_user(self, email: str, name: str, pw_hash: Optional[str] = None, pw_salt: Optional[str] = None, google: bool = False) -> Optional[User]:
        """Create an account. Returns ``None`` if the email is already registered."""
        with self.connect() as conn:
            try:
                cur = conn.execute("INSERT INTO users (email, name, pw_hash, pw_salt, google, created_at) VALUES (?,?,?,?,?,?)",
                                   (email.strip().lower(), name, pw_hash, pw_salt, int(google), _now()))
            except sqlite3.IntegrityError:
                return None
            return self._user(conn.execute("SELECT id, email, name FROM users WHERE id = ?", (cur.lastrowid,)).fetchone())

    def get_user_by_email(self, email: str) -> Optional[tuple[User, Optional[str], Optional[str]]]:
        with self.connect() as conn:
            row = conn.execute("SELECT id, email, name, pw_hash, pw_salt FROM users WHERE email = ? COLLATE NOCASE", (email.strip(),)).fetchone()
        return (self._user(row), row["pw_hash"], row["pw_salt"]) if row else None

    def get_user(self, user_id: int) -> Optional[User]:
        with self.connect() as conn:
            row = conn.execute("SELECT id, email, name FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._user(row) if row else None

    def touch_login(self, user_id: int) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (_now(), user_id))

    def rename_user(self, user_id: int, name: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE users SET name = ? WHERE id = ?", (name, user_id))

    def delete_user(self, user_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    def record_login_failure(self, email: str) -> None:
        with self.connect() as conn:
            conn.execute("INSERT INTO login_failures (email, at) VALUES (?, ?)", (email.strip(), _now()))

    def recent_failures(self, email: str, minutes: int = config.LOCKOUT_MINUTES) -> int:
        since = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat(timespec="seconds")
        with self.connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM login_failures WHERE email = ? COLLATE NOCASE AND at >= ?", (email.strip(), since)).fetchone()[0]

    def clear_failures(self, email: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM login_failures WHERE email = ? COLLATE NOCASE", (email.strip(),))

    # --------------------------------------------------------- question log
    def seen_ids(self, user_id: int, subject: Optional[str] = None) -> set[str]:
        with self.connect() as conn:
            if subject:
                rows = conn.execute("SELECT qid FROM question_log WHERE user_id = ? AND subject = ?", (user_id, subject)).fetchall()
            else:
                rows = conn.execute("SELECT qid FROM question_log WHERE user_id = ?", (user_id,)).fetchall()
        return {r["qid"] for r in rows}

    def log_questions(self, user_id: int, rows: list[dict[str, Any]]) -> None:
        """Mark questions as seen. Duplicates are ignored (UNIQUE user_id + qid), so nothing is ever counted twice."""
        with self.connect() as conn:
            conn.executemany(
                "INSERT OR IGNORE INTO question_log (user_id, qid, subject, topic, difficulty, mode, correct, answered, at) VALUES (?,?,?,?,?,?,?,?,?)",
                [(user_id, r["qid"], r["subject"], r["topic"], r["difficulty"], r["mode"], int(r["correct"]), int(r.get("answered", 1)), _now()) for r in rows])

    def subject_summary(self, user_id: int) -> dict[str, dict[str, int]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT subject, COUNT(*) n, SUM(correct) ok FROM question_log WHERE user_id = ? AND answered = 1 GROUP BY subject", (user_id,)).fetchall()
        return {r["subject"]: {"answered": r["n"], "correct": r["ok"] or 0} for r in rows}

    def topic_summary(self, user_id: int, subject: str) -> dict[str, dict[str, int]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT topic, COUNT(*) n, SUM(correct) ok FROM question_log WHERE user_id = ? AND subject = ? AND answered = 1 GROUP BY topic", (user_id, subject)).fetchall()
        return {r["topic"]: {"answered": r["n"], "correct": r["ok"] or 0} for r in rows}

    def difficulty_summary(self, user_id: int) -> dict[str, dict[str, int]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT difficulty, COUNT(*) n, SUM(correct) ok FROM question_log WHERE user_id = ? AND answered = 1 GROUP BY difficulty", (user_id,)).fetchall()
        return {r["difficulty"]: {"answered": r["n"], "correct": r["ok"] or 0} for r in rows}

    def total_xp(self, user_id: int) -> int:
        with self.connect() as conn:
            return int(conn.execute(f"SELECT COALESCE({_XP_SQL}, 0) FROM question_log WHERE user_id = ?", (user_id,)).fetchone()[0])

    def last_subject(self, user_id: int) -> Optional[str]:
        with self.connect() as conn:
            row = conn.execute("SELECT subject FROM question_log WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
        return row["subject"] if row else None

    def activity_stamps(self, user_id: int) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute("SELECT at FROM question_log WHERE user_id = ? UNION SELECT finished_at FROM attempts WHERE user_id = ?", (user_id, user_id)).fetchall()
        return [r[0] for r in rows]

    # -------------------------------------------------------------- attempts
    def save_attempt(self, user_id: int, mode: str, subject: str, total: int, correct: int, percent: float, passed: bool, grade: str,
                     started_at: str, duration_sec: int, details: list[dict], challenge_date: Optional[str] = None) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """INSERT INTO attempts (user_id, mode, subject, total, correct, percent, passed, grade, started_at, finished_at, duration_sec, challenge_date, details)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (user_id, mode, subject, total, correct, percent, int(passed), grade, started_at, _now(), duration_sec, challenge_date, json.dumps(details)))
            return int(cur.lastrowid)

    def get_attempt(self, attempt_id: int) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT a.*, u.name AS user_name FROM attempts a JOIN users u ON u.id = a.user_id WHERE a.id = ?", (attempt_id,)).fetchone()
        if not row:
            return None
        out = dict(row)
        out["details"] = json.loads(out["details"] or "[]")
        return out

    def attempts(self, user_id: int, mode: Optional[str] = None, limit: int = 100) -> list[dict[str, Any]]:
        sql = "SELECT id, mode, subject, total, correct, percent, passed, grade, started_at, finished_at, duration_sec, challenge_date FROM attempts WHERE user_id = ?"
        args: list[Any] = [user_id]
        if mode:
            sql += " AND mode = ?"; args.append(mode)
        sql += " ORDER BY id DESC LIMIT ?"; args.append(limit)
        with self.connect() as conn:
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def best_exams(self, user_id: int) -> dict[str, dict[str, Any]]:
        """Best exam attempt per subject (highest percent, earliest if tied)."""
        with self.connect() as conn:
            rows = conn.execute("SELECT id, subject, total, correct, percent, passed, grade, finished_at FROM attempts WHERE user_id = ? AND mode = 'exam' ORDER BY percent DESC, id ASC", (user_id,)).fetchall()
        best: dict[str, dict[str, Any]] = {}
        for r in rows:
            best.setdefault(r["subject"], dict(r))
        return best

    def passed_exams(self, user_id: int) -> list[dict[str, Any]]:
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT id, subject, total, correct, percent, grade, finished_at FROM attempts WHERE user_id = ? AND mode = 'exam' AND passed = 1 ORDER BY id DESC", (user_id,)).fetchall()]

    def daily_attempt(self, user_id: int, day: str) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT id, correct, total, percent, duration_sec FROM attempts WHERE user_id = ? AND mode = 'daily' AND challenge_date = ? ORDER BY id LIMIT 1", (user_id, day)).fetchone()
        return dict(row) if row else None

    # ----------------------------------------------------------- leaderboards
    def daily_leaderboard(self, day: str, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT u.id AS user_id, u.name, a.correct, a.total, a.percent, a.duration_sec FROM attempts a JOIN users u ON u.id = a.user_id
                   WHERE a.mode = 'daily' AND a.challenge_date = ? AND a.id = (SELECT MIN(id) FROM attempts WHERE user_id = a.user_id AND mode = 'daily' AND challenge_date = a.challenge_date)
                   ORDER BY a.correct DESC, a.duration_sec ASC LIMIT ?""", (day, limit)).fetchall()
        return [dict(r) for r in rows]

    def xp_leaderboard(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                f"""SELECT u.id AS user_id, u.name, COALESCE({_XP_SQL}, 0) AS xp, COUNT(q.id) AS answered, COALESCE(SUM(q.correct), 0) AS correct
                    FROM users u JOIN question_log q ON q.user_id = u.id GROUP BY u.id ORDER BY xp DESC, answered ASC LIMIT ?""", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def subject_leaderboard(self, subject: str, limit: int = 20) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT u.id AS user_id, u.name, MAX(a.percent) AS best, MAX(a.passed) AS passed, COUNT(*) AS attempts FROM attempts a JOIN users u ON u.id = a.user_id
                   WHERE a.mode = 'exam' AND a.subject = ? GROUP BY u.id ORDER BY best DESC, attempts ASC LIMIT ?""", (subject, limit)).fetchall()
        return [dict(r) for r in rows]

    def platform_stats(self) -> dict[str, int]:
        with self.connect() as conn:
            return {
                "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "answered": conn.execute("SELECT COUNT(*) FROM question_log WHERE answered = 1").fetchone()[0],
                "certificates": conn.execute("SELECT COUNT(*) FROM attempts WHERE mode = 'exam' AND passed = 1").fetchone()[0],
                "exams": conn.execute("SELECT COUNT(*) FROM attempts WHERE mode = 'exam'").fetchone()[0],
            }
