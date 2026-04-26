import time
import random
import re
from typing import List, Dict
from ddgs import DDGS
from JobHunterAgent.config.settings import settings

class SearchTool:
    def __init__(self):
        self.max_retries = 3
        self.base_delay = 2
        # Deterministic exclusion patterns for common non-job URLs
        self.excluded_patterns = re.compile(
            r'/(blog|article|course|tutorial|help|docs|documentation|wiki|press|news|category|tag|archive|forum|search|theme|template|video)/',
            re.IGNORECASE
        )
        self.excluded_domains = {
            'coursera.org', 'udemy.com', 'youtube.com', 'medium.com', 'dev.to', 
            'reddit.com', 'quora.com', 'stackoverflow.com', 'github.com', 'gist.github.com'
        }
        # Priority patterns (ATS, job boards, career pages)
        self.priority_patterns = re.compile(
            r'(greenhouse\.io|lever\.co|workable\.com|ashbyhq\.com|jobs\.|careers\.|apply\.|job\.|recrutamento)',
            re.IGNORECASE
        )

    def is_valid_job_url(self, url: str) -> bool:
        """Determines if a URL is likely a job vacancy based on deterministic rules."""
        from urllib.parse import urlparse
        parsed = urlparse(url.lower())
        domain = parsed.netloc.replace('www.', '')
        
        # Priority whitelist: If it's a known ATS or career portal, it's valid regardless of path
        if self.is_priority_job_url(url):
            return True

        if domain in self.excluded_domains:
            return False
        
        # Less aggressive path blocking: only block if it looks like a directory/list but NOT a specific job
        path_lower = parsed.path.lower()
        if self.excluded_patterns.search(path_lower):
            # Check if it might still be a job despite the pattern (e.g. /blog/we-are-hiring-python-dev)
            if any(kw in path_lower for kw in ['job', 'vacancy', 'hiring', 'career']):
                return True
            return False
            
        return True

    def is_priority_job_url(self, url: str) -> bool:
        """Determines if a URL is from a high-quality source (ATS or career domain)."""
        url_lower = url.lower()
        # Explicit ATS/Job portal domains
        ats_domains = ['greenhouse.io', 'lever.co', 'workable.com', 'ashbyhq.com', 'remotive.com', 'breezy.hr', 'smartrecruiters.com']
        if any(domain in url_lower for domain in ats_domains):
            return True
            
        return bool(self.priority_patterns.search(url_lower))

    def search_jobs(self, query: str, max_results: int = 10) -> List[Dict]:
        """Searches for jobs using DuckDuckGo with retry and UA rotation."""
        for attempt in range(self.max_retries):
            try:
                results = []
                
                with DDGS() as ddgs:
                    ddgs_gen = ddgs.text(
                        f"{query} job vacancies",
                        region='wt-wt',
                        safesearch='moderate',
                        timelimit='m',
                        max_results=max_results
                    )
                    
                    for r in ddgs_gen:
                        results.append({
                            "title": r['title'],
                            "url": r['href'],
                            "snippet": r['body'],
                            "source": "duckduckgo"
                        })
                
                return results

            except Exception as e:
                print(f"[SearchTool] Attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    sleep_time = self.base_delay * (2 ** attempt) + random.uniform(0, 1)
                    print(f"[SearchTool] Retrying in {sleep_time:.2f}s...")
                    time.sleep(sleep_time)
                else:
                    print("[SearchTool] Max retries reached. Returning empty list.")
                    return []

search_tool = SearchTool()
