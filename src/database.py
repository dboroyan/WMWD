"""
WMWD Database Module
Handles SQLite database schema and operations
"""

import sqlite3
from datetime import datetime, date
from pathlib import Path
from typing import Optional, List, Dict, Any


class WMWDDatabase:
    """Database manager for WMWD system"""

    def __init__(self, db_path: str = "data/wmwd.db"):
        """Initialize database connection"""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self.init_database()

    def get_connection(self) -> sqlite3.Connection:
        """Get or create database connection"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # Access columns by name
        return self.conn

    def init_database(self):
        """Create database tables if they don't exist"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Forecasters table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecasters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                handle TEXT NOT NULL,
                tier TEXT CHECK(tier IN ('trust_tree', 'watch_list', 'fire')) DEFAULT 'watch_list',
                total_events INTEGER DEFAULT 0,
                avg_score REAL DEFAULT 0.0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Forecasts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS forecasts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                forecaster_id INTEGER NOT NULL,
                forecast_date TIMESTAMP NOT NULL,
                event_date DATE NOT NULL,
                snow_prediction REAL,
                rain_prediction REAL,
                temp_high INTEGER,
                temp_low INTEGER,
                notes TEXT,
                source_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (forecaster_id) REFERENCES forecasters(id)
            )
        """)

        # Actuals table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS actuals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_date DATE NOT NULL UNIQUE,
                snow_actual REAL,
                rain_actual REAL,
                temp_high_actual INTEGER,
                temp_low_actual INTEGER,
                data_source TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Grades table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS grades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                forecaster_id INTEGER NOT NULL,
                event_date DATE NOT NULL,
                forecast_id INTEGER,
                grade TEXT NOT NULL,
                score INTEGER NOT NULL,
                commentary TEXT,
                posted BOOLEAN DEFAULT 0,
                posted_date TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (forecaster_id) REFERENCES forecasters(id),
                FOREIGN KEY (forecast_id) REFERENCES forecasts(id),
                UNIQUE(forecaster_id, event_date)
            )
        """)

        # Tweet queue table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tweet_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                grade_id INTEGER,
                tweet_text TEXT NOT NULL,
                status TEXT CHECK(status IN ('draft', 'approved', 'posted', 'rejected')) DEFAULT 'draft',
                scheduled_for TIMESTAMP,
                posted_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (grade_id) REFERENCES grades(id)
            )
        """)

        conn.commit()
        print(f"Database initialized at {self.db_path}")

    # Forecaster operations
    def add_forecaster(self, name: str, handle: str, tier: str = "watch_list") -> int:
        """Add a new forecaster"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO forecasters (name, handle, tier) VALUES (?, ?, ?)",
            (name, handle, tier)
        )
        conn.commit()
        return cursor.lastrowid

    def get_forecaster(self, name: str) -> Optional[Dict]:
        """Get forecaster by name"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM forecasters WHERE name = ?", (name,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_forecaster_by_id(self, forecaster_id: int) -> Optional[Dict]:
        """Get forecaster by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM forecasters WHERE id = ?", (forecaster_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def update_forecaster_tier(self, forecaster_id: int, tier: str):
        """Update forecaster's tier"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE forecasters SET tier = ?, last_updated = CURRENT_TIMESTAMP WHERE id = ?",
            (tier, forecaster_id)
        )
        conn.commit()

    def get_all_forecasters(self) -> List[Dict]:
        """Get all forecasters"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM forecasters ORDER BY avg_score DESC")
        return [dict(row) for row in cursor.fetchall()]

    # Forecast operations
    def add_forecast(self, forecaster_id: int, forecast_date: datetime, event_date: date,
                    snow: Optional[float] = None, rain: Optional[float] = None,
                    temp_high: Optional[int] = None, temp_low: Optional[int] = None,
                    notes: Optional[str] = None, source_url: Optional[str] = None) -> int:
        """Add a new forecast"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO forecasts
            (forecaster_id, forecast_date, event_date, snow_prediction, rain_prediction,
             temp_high, temp_low, notes, source_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (forecaster_id, forecast_date, event_date, snow, rain, temp_high, temp_low, notes, source_url))
        conn.commit()
        return cursor.lastrowid

    def get_forecasts_for_event(self, event_date: date) -> List[Dict]:
        """Get all forecasts for a specific event date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT f.*, fc.name, fc.handle
            FROM forecasts f
            JOIN forecasters fc ON f.forecaster_id = fc.id
            WHERE f.event_date = ?
            ORDER BY f.forecast_date
        """, (event_date,))
        return [dict(row) for row in cursor.fetchall()]

    # Actuals operations
    def add_actual(self, event_date: date, snow: Optional[float] = None,
                  rain: Optional[float] = None, temp_high: Optional[int] = None,
                  temp_low: Optional[int] = None, data_source: str = "NWS") -> int:
        """Add actual weather data for an event"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO actuals
            (event_date, snow_actual, rain_actual, temp_high_actual, temp_low_actual, data_source)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (event_date, snow, rain, temp_high, temp_low, data_source))
        conn.commit()
        return cursor.lastrowid

    def get_actual(self, event_date: date) -> Optional[Dict]:
        """Get actual weather data for an event date"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM actuals WHERE event_date = ?", (event_date,))
        row = cursor.fetchone()
        return dict(row) if row else None

    # Grade operations
    def add_grade(self, forecaster_id: int, event_date: date, forecast_id: Optional[int],
                 grade: str, score: int, commentary: Optional[str] = None) -> int:
        """Add a grade for a forecaster's prediction"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO grades
            (forecaster_id, event_date, forecast_id, grade, score, commentary)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (forecaster_id, event_date, forecast_id, grade, score, commentary))
        conn.commit()

        # Update forecaster stats
        self._update_forecaster_stats(forecaster_id)
        return cursor.lastrowid

    def get_grade(self, forecaster_id: int, event_date: date) -> Optional[Dict]:
        """Get grade for a forecaster on a specific event"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT g.*, fc.name, fc.handle
            FROM grades g
            JOIN forecasters fc ON g.forecaster_id = fc.id
            WHERE g.forecaster_id = ? AND g.event_date = ?
        """, (forecaster_id, event_date))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_unposted_grades(self) -> List[Dict]:
        """Get all grades that haven't been posted yet"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT g.*, fc.name, fc.handle
            FROM grades g
            JOIN forecasters fc ON g.forecaster_id = fc.id
            WHERE g.posted = 0
            ORDER BY g.event_date DESC, g.score DESC
        """)
        return [dict(row) for row in cursor.fetchall()]

    def mark_grade_posted(self, grade_id: int):
        """Mark a grade as posted"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE grades SET posted = 1, posted_date = CURRENT_TIMESTAMP WHERE id = ?",
            (grade_id,)
        )
        conn.commit()

    def _update_forecaster_stats(self, forecaster_id: int):
        """Update forecaster's total events and average score"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE forecasters
            SET total_events = (SELECT COUNT(*) FROM grades WHERE forecaster_id = ?),
                avg_score = (SELECT AVG(score) FROM grades WHERE forecaster_id = ?),
                last_updated = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (forecaster_id, forecaster_id, forecaster_id))
        conn.commit()

    # Tweet queue operations
    def add_to_queue(self, tweet_text: str, grade_id: Optional[int] = None,
                    status: str = "draft") -> int:
        """Add tweet to queue"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tweet_queue (grade_id, tweet_text, status) VALUES (?, ?, ?)",
            (grade_id, tweet_text, status)
        )
        conn.commit()
        return cursor.lastrowid

    def get_draft_tweets(self) -> List[Dict]:
        """Get all draft tweets"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT tq.*, g.event_date, fc.name as forecaster_name
            FROM tweet_queue tq
            LEFT JOIN grades g ON tq.grade_id = g.id
            LEFT JOIN forecasters fc ON g.forecaster_id = fc.id
            WHERE tq.status = 'draft'
            ORDER BY tq.created_at DESC
        """)
        return [dict(row) for row in cursor.fetchall()]

    def update_tweet_status(self, tweet_id: int, status: str):
        """Update tweet status"""
        conn = self.get_connection()
        cursor = conn.cursor()
        if status == "posted":
            cursor.execute(
                "UPDATE tweet_queue SET status = ?, posted_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, tweet_id)
            )
        else:
            cursor.execute(
                "UPDATE tweet_queue SET status = ? WHERE id = ?",
                (status, tweet_id)
            )
        conn.commit()

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            self.conn = None


if __name__ == "__main__":
    # Test database creation
    db = WMWDDatabase()
    print("Database tables created successfully")

    # Test adding a forecaster
    forecaster_id = db.add_forecaster("Willy C", "@weatherwilly", "trust_tree")
    print(f"Added forecaster with ID: {forecaster_id}")

    # Test retrieving forecaster
    forecaster = db.get_forecaster("Willy C")
    print(f"Retrieved forecaster: {forecaster}")

    db.close()
