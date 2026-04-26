import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Settings:
    # LM Studio Configuration
    LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
    LM_STUDIO_TIMEOUT = int(os.getenv("LM_STUDIO_TIMEOUT", "60"))
    LM_STUDIO_MAX_RETRIES = int(os.getenv("LM_STUDIO_MAX_RETRIES", "3"))
    LM_STUDIO_RETRY_DELAY = int(os.getenv("LM_STUDIO_RETRY_DELAY", "2"))

    # Model Configuration
    MODEL_NAME = os.getenv("MODEL_NAME", "local-model")

    # App Settings
    DEBUG = os.getenv("DEBUG", "true").lower() == "true"
    SESSION_TIMEOUT = int(os.getenv("SESSION_TIMEOUT", "3600"))

    # Memory Settings
    DB_PATH = os.getenv("DB_PATH", "job_hunter.db")
    FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "job_embeddings.index")
    CACHE_PATH = os.getenv("CACHE_PATH", "llm_cache.db")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

settings = Settings()
