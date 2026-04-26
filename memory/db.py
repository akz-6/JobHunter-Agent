import sqlite3
import json
from contextlib import closing
from JobHunterAgent.config.settings import settings

class Database:
    def __init__(self, db_path=settings.DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initializes the SQLite database with required tables."""
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                cursor = conn.cursor()
                
                # Sessions table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sessions (
                        session_id TEXT PRIMARY KEY,
                        start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        end_time TIMESTAMP,
                        status TEXT
                    )
                ''')

                # Jobs table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS jobs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT,
                        job_id TEXT UNIQUE,
                        title TEXT,
                        company TEXT,
                        location TEXT,
                        salary TEXT,
                        description TEXT,
                        score REAL,
                        metadata TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (session_id) REFERENCES sessions (session_id)
                    )
                ''')
                
                # Create indices for performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_jobs_session ON jobs(session_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(score)')
                
                conn.commit()

    def save_job(self, job_data, session_id):
        """Saves or updates job information in the database."""
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO jobs (
                        session_id, job_id, title, company, location, salary, description, score, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    job_data.get('job_id'),
                    job_data.get('title'),
                    job_data.get('company'),
                    job_data.get('location'),
                    job_data.get('salary'),
                    job_data.get('description'),
                    job_data.get('score', 0.0),
                    json.dumps(job_data.get('metadata', {}))
                ))
                conn.commit()

    def get_session_jobs(self, session_id):
        """Retrieves all jobs associated with a specific session."""
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            with conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM jobs WHERE session_id = ? ORDER BY score DESC', (session_id,))
                return [dict(row) for row in cursor.fetchall()]

    def get_history(self, limit=10):
        """Returns a list of recent sessions."""
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            with conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM sessions ORDER BY start_time DESC LIMIT ?', (limit,))
                return [dict(row) for row in cursor.fetchall()]

    def get_last_session_id(self):
        """Returns the ID of the most recent session."""
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                cursor = conn.cursor()
                cursor.execute('SELECT session_id FROM sessions ORDER BY start_time DESC LIMIT 1')
                result = cursor.fetchone()
                return result[0] if result else None

db = Database()
