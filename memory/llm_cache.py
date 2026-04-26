import sqlite3
import hashlib
from contextlib import closing
from JobHunterAgent.config.settings import settings

class LLMCache:
    def __init__(self, cache_path=settings.CACHE_PATH):
        self.cache_path = cache_path
        self._init_cache()

    def _init_cache(self):
        """Initializes the cache table for LLM responses."""
        with closing(sqlite3.connect(self.cache_path)) as conn:
            with conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS llm_cache (
                        prompt_hash TEXT PRIMARY KEY,
                        prompt_text TEXT,
                        response_text TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                conn.commit()

    def _generate_hash(self, prompt: str) -> str:
        """Generates a SHA-256 hash for the given prompt."""
        return hashlib.sha256(prompt.encode('utf-8')).hexdigest()

    def get_cached_response(self, prompt: str):
        """Retrieves a cached response for the prompt, if it exists."""
        prompt_hash = self._generate_hash(prompt)
        with closing(sqlite3.connect(self.cache_path)) as conn:
            with conn:
                cursor = conn.cursor()
                cursor.execute('SELECT response_text FROM llm_cache WHERE prompt_hash = ?', (prompt_hash,))
                result = cursor.fetchone()
                return result[0] if result else None

    def cache_response(self, prompt: str, response: str):
        """Stores the response for a given prompt in the cache."""
        prompt_hash = self._generate_hash(prompt)
        with closing(sqlite3.connect(self.cache_path)) as conn:
            with conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO llm_cache (prompt_hash, prompt_text, response_text)
                    VALUES (?, ?, ?)
                ''', (prompt_hash, prompt, response))
                conn.commit()

llm_cache = LLMCache()
