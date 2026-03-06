from __future__ import annotations

import json
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "yard.db"
BACKUP_DIR = BASE_DIR / "backups"
EXPORT_DIR = BASE_DIR / "exports"


def _dict_factory(cursor: sqlite3.Cursor, row: tuple[Any, ...]) -> dict[str, Any]:
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


@contextmanager
def get_conn() -> Iterable[sqlite3.Connection]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = _dict_factory
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                internal_id TEXT UNIQUE,
                make TEXT NOT NULL,
                model TEXT NOT NULL,
                variant_trim TEXT,
                year INTEGER,
                registration_plate TEXT,
                vin TEXT UNIQUE,
                engine_code TEXT,
                engine_size TEXT,
                fuel_type TEXT,
                transmission TEXT,
                drive_type TEXT,
                body_type TEXT,
                colour TEXT,
                owner TEXT,
                purchase_source TEXT,
                purchase_date TEXT,
                purchase_price REAL DEFAULT 0,
                estimated_current_value REAL DEFAULT 0,
                estimated_parts_value REAL DEFAULT 0,
                estimated_restored_value REAL DEFAULT 0,
                yard_zone TEXT,
                specific_location TEXT,
                indoors_outdoors TEXT,
                accessible INTEGER DEFAULT 1,
                towable INTEGER DEFAULT 0,
                rollable INTEGER DEFAULT 0,
                moisture_risk INTEGER DEFAULT 5,
                rodent_risk INTEGER DEFAULT 5,
                cover_fitted INTEGER DEFAULT 0,
                keys_present INTEGER DEFAULT 0,
                number_of_keys INTEGER DEFAULT 0,
                logbook_present INTEGER DEFAULT 0,
                service_history_present INTEGER DEFAULT 0,
                mot_status TEXT,
                tax_status TEXT,
                import_status TEXT,
                last_road_use_date TEXT,
                last_known_running_date TEXT,
                best_use TEXT DEFAULT 'needs further inspection',
                feasible_repair TEXT DEFAULT 'maybe',
                put_on_road TEXT DEFAULT 'maybe',
                rusty_beyond_feasible_repair TEXT DEFAULT 'maybe',
                priority INTEGER DEFAULT 5,
                rarity INTEGER DEFAULT 5,
                sentimental_value INTEGER DEFAULT 5,
                personal_interest INTEGER DEFAULT 5,
                theft_risk INTEGER DEFAULT 5,
                weather_risk INTEGER DEFAULT 5,
                parts_scarcity INTEGER DEFAULT 5,
                notes TEXT,
                warnings TEXT,
                hero_image TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS condition_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER NOT NULL,
                body INTEGER DEFAULT 5,
                rust_severity INTEGER DEFAULT 5,
                chassis_integrity INTEGER DEFAULT 5,
                paint INTEGER DEFAULT 5,
                glass INTEGER DEFAULT 5,
                interior INTEGER DEFAULT 5,
                trim_completeness INTEGER DEFAULT 5,
                engine INTEGER DEFAULT 5,
                transmission INTEGER DEFAULT 5,
                cooling INTEGER DEFAULT 5,
                fuel_system INTEGER DEFAULT 5,
                brakes INTEGER DEFAULT 5,
                suspension INTEGER DEFAULT 5,
                steering INTEGER DEFAULT 5,
                electrical INTEGER DEFAULT 5,
                wiring INTEGER DEFAULT 5,
                exhaust INTEGER DEFAULT 5,
                tyres_wheels INTEGER DEFAULT 5,
                parts_completeness INTEGER DEFAULT 5,
                ease_of_recommissioning INTEGER DEFAULT 5,
                restoration_feasibility INTEGER DEFAULT 5,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
                UNIQUE(vehicle_id)
            );

            CREATE TABLE IF NOT EXISTS inspections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER NOT NULL,
                inspector TEXT,
                summary TEXT,
                fault_log TEXT,
                checklist_json TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER NOT NULL,
                path TEXT,
                caption TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER NOT NULL,
                path TEXT,
                attachment_type TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                color TEXT DEFAULT '#7dd3fc'
            );

            CREATE TABLE IF NOT EXISTS vehicle_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
                FOREIGN KEY(tag_id) REFERENCES tags(id) ON DELETE CASCADE,
                UNIQUE(vehicle_id, tag_id)
            );

            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS backups_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT,
                path TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def log_activity(action: str, details: str, vehicle_id: int | None = None) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO activity_logs(vehicle_id, action, details) VALUES(?,?,?)",
            (vehicle_id, action, details),
        )


def backup_database() -> str:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"yard_backup_{stamp}.db"
    target = BACKUP_DIR / filename
    shutil.copy2(DB_PATH, target)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO backups_metadata(filename, path) VALUES(?,?)",
            (filename, str(target)),
        )
    log_activity("backup", f"Database backup created: {filename}")
    return filename


def restore_database(filename: str) -> None:
    backup_file = BACKUP_DIR / filename
    if not backup_file.exists():
        raise FileNotFoundError(filename)
    shutil.copy2(backup_file, DB_PATH)


def to_json(value: dict[str, Any] | list[Any]) -> str:
    return json.dumps(value)


def from_json(value: str | None) -> Any:
    if not value:
        return None
    return json.loads(value)
