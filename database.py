"""Dual-backend persistence for NoticeBuddy AI.

- Local development: SQLite file (noticebuddy.db by default).
- Hosted deployments: set DATABASE_URL to a Supabase/PostgreSQL connection URI.
  The schema is created automatically on first launch.

For Supabase, use the Session Pooler URI from Project -> Connect and enable SSL
with sslmode=require. Never commit DATABASE_URL or any database password.
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

_DEFAULT_DB_PATH = Path(__file__).resolve().parent / "noticebuddy.db"
_DATABASE_URL: str | None = None


def configure_database(database_url: str | None = None) -> None:
    """Select PostgreSQL when DATABASE_URL is configured; otherwise use SQLite."""
    global _DATABASE_URL
    normalized = str(database_url or "").strip()
    if normalized and not normalized.startswith(("postgres://", "postgresql://")):
        raise ValueError("DATABASE_URL must be a PostgreSQL connection URI.")
    _DATABASE_URL = normalized or None


def database_backend() -> str:
    return "Supabase PostgreSQL" if _DATABASE_URL else "SQLite (local)"


def database_path() -> Path:
    configured = os.environ.get("NOTICEBUDDY_DB_PATH", "").strip()
    return Path(configured).expanduser() if configured else _DEFAULT_DB_PATH


class _PostgresConnection:
    """Small adapter so the same parameterized SQL works with SQLite and psycopg."""

    def __init__(self, connection: Any):
        self._connection = connection

    def execute(self, statement: str, parameters: tuple[Any, ...] = ()) -> Any:
        return self._connection.execute(statement.replace("?", "%s"), parameters)

    def executemany(self, statement: str, parameters: list[tuple[Any, ...]]) -> Any:
        cursor = self._connection.cursor()
        cursor.executemany(statement.replace("?", "%s"), parameters)
        return cursor

    def executescript(self, script: str) -> None:
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)


@contextmanager
def _connection() -> Iterator[Any]:
    if _DATABASE_URL:
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL is configured but psycopg is not installed. "
                "Add psycopg[binary] to requirements.txt."
            ) from exc

        connection = psycopg.connect(
            _DATABASE_URL,
            row_factory=dict_row,
            connect_timeout=12,
        )
        adapter = _PostgresConnection(connection)
    else:
        path = database_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(path), timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        adapter = connection

    try:
        yield adapter
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    """Create application tables and indexes if they do not exist."""
    with _connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                college TEXT NOT NULL,
                course TEXT NOT NULL,
                year TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notices (
                id TEXT PRIMARY KEY,
                student_email TEXT NOT NULL,
                title TEXT NOT NULL,
                source_text TEXT NOT NULL,
                explanation TEXT NOT NULL,
                language TEXT NOT NULL,
                analyzed_at TEXT NOT NULL,
                dates_json TEXT NOT NULL DEFAULT '[]',
                saved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(student_email) REFERENCES students(email) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_notices_student_created
                ON notices(student_email, created_at DESC);

            CREATE TABLE IF NOT EXISTS manual_deadlines (
                id TEXT PRIMARY KEY,
                student_email TEXT NOT NULL,
                due_date TEXT NOT NULL,
                label TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                kind TEXT NOT NULL DEFAULT 'Manual reminder',
                created_at TEXT NOT NULL,
                FOREIGN KEY(student_email) REFERENCES students(email) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_deadlines_student_date
                ON manual_deadlines(student_email, due_date);

            CREATE TABLE IF NOT EXISTS action_tasks (
                id TEXT PRIMARY KEY,
                student_email TEXT NOT NULL,
                task_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(student_email) REFERENCES students(email) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_tasks_student
                ON action_tasks(student_email);

            CREATE TABLE IF NOT EXISTS notice_chats (
                student_email TEXT NOT NULL,
                notice_id TEXT NOT NULL,
                messages_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL,
                PRIMARY KEY(student_email, notice_id),
                FOREIGN KEY(student_email) REFERENCES students(email) ON DELETE CASCADE,
                FOREIGN KEY(notice_id) REFERENCES notices(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chat_workspaces (
                student_email TEXT NOT NULL,
                notice_id TEXT NOT NULL,
                title TEXT NOT NULL,
                source_text TEXT NOT NULL,
                language TEXT NOT NULL,
                messages_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL,
                PRIMARY KEY(student_email, notice_id),
                FOREIGN KEY(student_email) REFERENCES students(email) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_chat_workspaces_student_updated
                ON chat_workspaces(student_email, updated_at DESC);
            """
        )


def create_student(account: dict[str, Any]) -> bool:
    """Insert a student. Return False when the email is already registered."""
    email = str(account.get("email", "")).strip().lower()
    if not email:
        raise ValueError("Student email is required.")
    with _connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO students
                (email, name, college, course, year, password_hash, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(email) DO NOTHING
            """,
            (
                email,
                str(account.get("name", "Student")).strip(),
                str(account.get("college", "")).strip(),
                str(account.get("course", "")).strip(),
                str(account.get("year", "")).strip(),
                str(account.get("password_hash", "")),
                _now(),
            ),
        )
        return cursor.rowcount == 1


def get_student(email: str) -> dict[str, Any] | None:
    normalized = str(email or "").strip().lower()
    with _connection() as conn:
        row = conn.execute(
            "SELECT email, name, college, course, year, password_hash, created_at "
            "FROM students WHERE email = ?",
            (normalized,),
        ).fetchone()
    return dict(row) if row else None


def save_notice(student_email: str, record: dict[str, Any]) -> None:
    with _connection() as conn:
        conn.execute(
            """
            INSERT INTO notices
                (id, student_email, title, source_text, explanation, language,
                 analyzed_at, dates_json, saved, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title=excluded.title,
                source_text=excluded.source_text,
                explanation=excluded.explanation,
                language=excluded.language,
                analyzed_at=excluded.analyzed_at,
                dates_json=excluded.dates_json,
                saved=excluded.saved
            WHERE notices.student_email=excluded.student_email
            """,
            (
                str(record["id"]),
                str(student_email).strip().lower(),
                str(record.get("title", "Notice analysis")),
                str(record.get("source_text", "")),
                str(record.get("explanation", "")),
                str(record.get("language", "English")),
                str(record.get("analyzed_at", "")),
                json.dumps(record.get("dates", []), ensure_ascii=False),
                int(bool(record.get("saved", False))),
                _now(),
            ),
        )


def list_notices(student_email: str) -> list[dict[str, Any]]:
    with _connection() as conn:
        rows = conn.execute(
            "SELECT id, title, source_text, explanation, language, analyzed_at, "
            "dates_json, saved FROM notices WHERE student_email = ? "
            "ORDER BY created_at DESC",
            (str(student_email).strip().lower(),),
        ).fetchall()
    records: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        try:
            item["dates"] = json.loads(item.pop("dates_json") or "[]")
        except (TypeError, json.JSONDecodeError):
            item["dates"] = []
        item["saved"] = bool(item["saved"])
        records.append(item)
    return records


def set_notice_saved(student_email: str, notice_id: str, saved: bool) -> None:
    with _connection() as conn:
        conn.execute(
            "UPDATE notices SET saved = ? WHERE id = ? AND student_email = ?",
            (int(bool(saved)), str(notice_id), str(student_email).strip().lower()),
        )


def delete_notice(student_email: str, notice_id: str) -> None:
    with _connection() as conn:
        conn.execute(
            "DELETE FROM notices WHERE id = ? AND student_email = ?",
            (str(notice_id), str(student_email).strip().lower()),
        )


def save_manual_deadline(student_email: str, item: dict[str, Any]) -> None:
    with _connection() as conn:
        conn.execute(
            """
            INSERT INTO manual_deadlines
                (id, student_email, due_date, label, note, kind, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                due_date=excluded.due_date, label=excluded.label,
                note=excluded.note, kind=excluded.kind
            WHERE manual_deadlines.student_email=excluded.student_email
            """,
            (
                str(item["id"]),
                str(student_email).strip().lower(),
                str(item.get("date", "")),
                str(item.get("label", "Reminder")),
                str(item.get("note", "")),
                str(item.get("kind", "Manual reminder")),
                _now(),
            ),
        )


def list_manual_deadlines(student_email: str) -> list[dict[str, Any]]:
    with _connection() as conn:
        rows = conn.execute(
            "SELECT id, due_date, label, note, kind FROM manual_deadlines "
            "WHERE student_email = ? ORDER BY due_date",
            (str(student_email).strip().lower(),),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "date": row["due_date"],
            "label": row["label"],
            "note": row["note"],
            "kind": row["kind"],
        }
        for row in rows
    ]


def replace_action_tasks(student_email: str, tasks: list[dict[str, Any]]) -> None:
    email = str(student_email).strip().lower()
    with _connection() as conn:
        conn.execute("DELETE FROM action_tasks WHERE student_email = ?", (email,))
        conn.executemany(
            "INSERT INTO action_tasks (id, student_email, task_json, created_at) "
            "VALUES (?, ?, ?, ?)",
            [
                (
                    str(task["id"]),
                    email,
                    json.dumps(task, ensure_ascii=False),
                    _now(),
                )
                for task in tasks
            ],
        )


def list_action_tasks(student_email: str) -> list[dict[str, Any]]:
    with _connection() as conn:
        rows = conn.execute(
            "SELECT task_json FROM action_tasks WHERE student_email = ? ORDER BY created_at",
            (str(student_email).strip().lower(),),
        ).fetchall()
    tasks: list[dict[str, Any]] = []
    for row in rows:
        try:
            value = json.loads(row["task_json"])
            if isinstance(value, dict):
                tasks.append(value)
        except (TypeError, json.JSONDecodeError):
            continue
    return tasks


def save_notice_chat(student_email: str, notice_id: str, messages: list[dict[str, Any]]) -> None:
    with _connection() as conn:
        conn.execute(
            """
            INSERT INTO notice_chats (student_email, notice_id, messages_json, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(student_email, notice_id) DO UPDATE SET
                messages_json=excluded.messages_json, updated_at=excluded.updated_at
            """,
            (
                str(student_email).strip().lower(),
                str(notice_id),
                json.dumps(messages, ensure_ascii=False),
                _now(),
            ),
        )


def list_notice_chats(student_email: str) -> dict[str, list[dict[str, Any]]]:
    with _connection() as conn:
        rows = conn.execute(
            "SELECT notice_id, messages_json FROM notice_chats WHERE student_email = ?",
            (str(student_email).strip().lower(),),
        ).fetchall()
    chats: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        try:
            messages = json.loads(row["messages_json"] or "[]")
            chats[row["notice_id"]] = messages if isinstance(messages, list) else []
        except (TypeError, json.JSONDecodeError):
            chats[row["notice_id"]] = []
    return chats


def save_chat_workspace(student_email: str, workspace: dict[str, Any], messages: list[dict[str, Any]]) -> None:
    """Persist the standalone Notice Chat workspace independently of Analyzer history."""
    with _connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_workspaces
                (student_email, notice_id, title, source_text, language, messages_json, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_email, notice_id) DO UPDATE SET
                title=excluded.title,
                source_text=excluded.source_text,
                language=excluded.language,
                messages_json=excluded.messages_json,
                updated_at=excluded.updated_at
            """,
            (
                str(student_email).strip().lower(),
                str(workspace["id"]),
                str(workspace.get("title", "Uploaded notice")),
                str(workspace.get("source_text", "")),
                str(workspace.get("language", "English")),
                json.dumps(messages, ensure_ascii=False),
                _now(),
            ),
        )


def get_latest_chat_workspace(student_email: str) -> dict[str, Any] | None:
    with _connection() as conn:
        row = conn.execute(
            """
            SELECT notice_id, title, source_text, language, messages_json
            FROM chat_workspaces
            WHERE student_email = ?
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (str(student_email).strip().lower(),),
        ).fetchone()
    if not row:
        return None
    try:
        messages = json.loads(row["messages_json"] or "[]")
    except (TypeError, json.JSONDecodeError):
        messages = []
    return {
        "id": row["notice_id"],
        "title": row["title"],
        "source_text": row["source_text"],
        "language": row["language"],
        "messages": messages if isinstance(messages, list) else [],
    }
