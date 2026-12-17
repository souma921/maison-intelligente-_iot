
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).parent / "home.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    connection = get_connection()

    try:
        connection.executescript("""

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS houses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                name TEXT NOT NULL,
                home_type TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                house_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                room_type TEXT NOT NULL,
                FOREIGN KEY (house_id) REFERENCES houses(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                house_id INTEGER NOT NULL,
                device_uid TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                status TEXT DEFAULT 'offline',
                last_seen TIMESTAMP,
                FOREIGN KEY (house_id) REFERENCES houses(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS sensors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                sensor_type TEXT NOT NULL,
                status TEXT DEFAULT 'active',
                FOREIGN KEY (room_id) REFERENCES rooms(id)
                    ON DELETE CASCADE
            );



CREATE TABLE IF NOT EXISTS actuators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    actuator_type TEXT NOT NULL,
    status TEXT DEFAULT 'off',
    target_temperature REAL DEFAULT 24,
    mode TEXT DEFAULT 'cooling',
    FOREIGN KEY (room_id) REFERENCES rooms(id)
        ON DELETE CASCADE
);



            CREATE TABLE IF NOT EXISTS measurements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id INTEGER NOT NULL,
                value REAL NOT NULL,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sensor_id) REFERENCES sensors(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                house_id INTEGER NOT NULL,
                sensor_id INTEGER,
                message TEXT NOT NULL,
                severity TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (house_id) REFERENCES houses(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (sensor_id) REFERENCES sensors(id)
                    ON DELETE SET NULL
            );

        """)

        sensor_columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(sensors)"
            ).fetchall()
        ]

        if "device_id" not in sensor_columns:
            connection.execute("""
                ALTER TABLE sensors
                ADD COLUMN device_id INTEGER
                REFERENCES devices(id) ON DELETE SET NULL
            """)

        if "sensor_uid" not in sensor_columns:
            connection.execute("""
                ALTER TABLE sensors
                ADD COLUMN sensor_uid TEXT
            """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_sensors_sensor_uid
            ON sensors(sensor_uid)
            WHERE sensor_uid IS NOT NULL
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
