import hashlib
from simhash import Simhash
from typing import List, Dict, Set

class DedupTool:
    def __init__(self, threshold: int = 5):
        self.seen_urls: Set[str] = set()
        self.seen_simhashes: List[Simhash] = []
        self.threshold = threshold # Hamming distance threshold for Simhash

    def is_duplicate(self, url: str, content: str) -> bool:
        """Determines if a job is a duplicate based on URL or content similarity."""
        # 1. Check URL (exact)
        if self._is_url_duplicate(url):
            print(f"[DedupTool] URL Duplicate: {url}")
            return True
            
        # 2. Check Content Similarity (Simhash)
        if self._is_content_duplicate(content):
            print(f"[DedupTool] Content Similarity Duplicate detected.")
            return True
            
        return False

    def mark_as_processed(self, url: str, content: str):
        """Adds URL and Simhash to seen sets/lists."""
        self.seen_urls.add(url)
        self.seen_simhashes.append(Simhash(content))

    def _is_url_duplicate(self, url: str) -> bool:
        """Simple URL-based check."""
        return url in self.seen_urls

    def _is_content_duplicate(self, content: str) -> bool:
        """Checks Simhash Hamming distance against previously seen content."""
        if not content or len(content) < 50:
            return False
            
        new_hash = Simhash(content)
        for existing_hash in self.seen_simhashes:
            if new_hash.distance(existing_hash) <= self.threshold:
                return True
        return False

    def clear(self):
        """Clears seen sets for a new session."""
        self.seen_urls.clear()
        self.seen_simhashes.clear()

dedup_tool = DedupTool()
