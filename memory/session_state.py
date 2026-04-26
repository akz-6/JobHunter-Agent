from typing import List, Dict

class SessionState:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.extracted_jobs: List[Dict] = []
        self.metadata: Dict = {}

    def add_extracted_job(self, job: Dict):
        """Adds a newly extracted job to the current session state."""
        self.extracted_jobs.append(job)

    def get_all_jobs(self) -> List[Dict]:
        """Returns all jobs extracted during the session."""
        return self.extracted_jobs

    def clear_jobs(self):
        """Clears the list of extracted jobs for the session."""
        self.extracted_jobs = []

    def update_metadata(self, key: str, value):
        """Updates a metadata field in the session state."""
        self.metadata[key] = value

    def get_metadata(self, key: str, default=None):
        """Retrieves a metadata field value from the session state."""
        return self.metadata.get(key, default)
