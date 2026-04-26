import re
import json
from typing import Dict, List, Union, Any
from JobHunterAgent.core.openclaude_bridge import open_claude

class ExtractorTool:
    def __init__(self):
        self.job_schema = {
            "title": "string",
            "company": "string",
            "location": "string",
            "salary": "string",
            "description": "string",
            "requirements": "list of strings",
            "benefits": "list of strings"
        }
        self.aggregator_signals = [
            "Top AI Jobs", "Updated Daily", "Get notified when a new job is posted",
            "weekly newsletter", "Latest remote jobs", "hand-picked jobs"
        ]

    def normalize_llm_output(self, result: Any) -> Union[Dict, List, None]:
        """Normalize LLM output into a predictable Python object."""
        if result is None:
            return None
            
        print(f"[ExtractorTool] Normalizing LLM output type: {type(result)}")
        
        if isinstance(result, dict):
            if "raw" in result and isinstance(result["raw"], str):
                # Try to parse raw string as JSON
                try:
                    clean_text = result["raw"].strip()
                    if "```json" in clean_text:
                        clean_text = clean_text.split("```json")[1].split("```")[0].strip()
                    elif "```" in clean_text:
                        clean_text = clean_text.split("```")[1].split("```")[0].strip()
                    return json.loads(clean_text)
                except json.JSONDecodeError:
                    return result # Keep as {"raw": "..."}
            return result

        if isinstance(result, list):
            return result

        if isinstance(result, str):
            try:
                return json.loads(result)
            except json.JSONDecodeError:
                try:
                    clean_text = result.strip()
                    if "```json" in clean_text:
                        clean_text = clean_text.split("```json")[1].split("```")[0].strip()
                    elif "```" in clean_text:
                        clean_text = clean_text.split("```")[1].split("```")[0].strip()
                    return json.loads(clean_text)
                except json.JSONDecodeError:
                    return {"raw": result}
        
        return None

    def is_aggregator_page(self, text: str) -> bool:
        """Lightweight guard for obvious aggregator/newsletter pages."""
        text_preview = text[:2000].lower()
        signal_count = sum(1 for signal in self.aggregator_signals if signal.lower() in text_preview)
        
        # Also check for many repeated job titles patterns if needed, 
        # but let's stick to the signals first.
        if signal_count >= 2:
            print(f"[ExtractorTool] Aggregator signals detected ({signal_count}). High confidence aggregator.")
            return True
        return False

    def extract_job_data(self, html_text: str) -> Dict:
        """Extracts structured job data from text using LLM, with regex fallback."""
        if self.is_aggregator_page(html_text):
            print("[ExtractorTool] Skipping aggregator page.")
            return {"error": "Aggregator page skipped", "method": "aggregator_guard"}

        try:
            print("[ExtractorTool] Attempting LLM extraction...")
            # Limit text length to avoid LLM context issues
            prompt_text = html_text[:5000] 
            raw_result = open_claude.extract_structured(prompt_text, self.job_schema)
            
            normalized = self.normalize_llm_output(raw_result)
            
            extracted = None
            if isinstance(normalized, dict):
                if "raw" in normalized:
                    print("[ExtractorTool] Received raw text from LLM. Attempting manual heuristic parse...")
                    extracted = self._heuristic_parse(normalized["raw"])
                else:
                    extracted = normalized
            elif isinstance(normalized, list):
                print(f"[ExtractorTool] LLM returned a list of {len(normalized)} items. Selecting first valid.")
            # Filter for items that look like jobs
                valid_jobs = [
                    item for item in normalized 
                    if isinstance(item, dict) and item.get("title") and item.get("title").lower() not in ["string", "none", "unknown title", ""]
                ]
                if valid_jobs:
                    extracted = valid_jobs[0]
            
            if extracted and extracted.get("title") and extracted.get("title").lower() not in ["unknown title", "string", "none", ""]:
                print(f"[ExtractorTool] Successful extraction: {extracted.get('title')}")
                return extracted
            
            print("[ExtractorTool] LLM extraction returned insufficient data. Falling back to regex...")
            
        except Exception as e:
            print(f"[ExtractorTool] LLM error: {e}. Falling back to regex...")

        # Step 2: Fallback to regex-based extraction (improved heuristics)
        return self._regex_fallback(html_text)

    def _heuristic_parse(self, raw_text: str) -> Dict:
        """Attempts to find structured info in raw text using common patterns."""
        data = {}
        # Simple line-based search for labels
        for line in raw_text.split('\n'):
            line = line.strip()
            if not line: continue
            if ":" in line:
                parts = line.split(":", 1)
                key = parts[0].lower()
                val = parts[1].strip()
                if "title" in key: data["title"] = val
                elif "company" in key: data["company"] = val
                elif "location" in key: data["location"] = val
                elif "salary" in key: data["salary"] = val
        
        # If still missing key info, try regex on the raw text
        if not data.get("title") or data.get("title") == "Unknown Title":
            return self._regex_fallback(raw_text)
        return data

    def _regex_fallback(self, text: str) -> Dict:
        """Improved fallback method to extract basic job info using regex."""
        title_patterns = [
            r'(?i)Title:\s*(.*)',
            r'(?i)Role:\s*(.*)',
            r'(?i)Position:\s*(.*)',
            r'(?i)Job Title:\s*(.*)',
            r'(?i)Software Engineer|Developer|Architect|Lead' 
        ]
        company_patterns = [
            r'(?i)Company:\s*(.*)',
            r'(?i)Organization:\s*(.*)',
            r'(?i)At\s+([A-Z][a-z]+(\s+[A-Z][a-z]+)*)', 
        ]

        title = "Unknown Title"
        for p in title_patterns:
            match = re.search(p, text)
            if match:
                title = match.group(1).strip() if match.groups() else match.group(0).strip()
                break
        
        company = "Unknown Company"
        for p in company_patterns:
            match = re.search(p, text)
            if match:
                company = match.group(1).strip() if match.groups() else match.group(0).strip()
                break

        location_match = re.search(r'(?i)(location|city|remote):\s*(.*)', text)
        salary_match = re.search(r'(?i)(salary|compensation|pay):\s*(.*)', text)

        return {
            "title": title,
            "company": company,
            "location": location_match.group(2).strip() if location_match else "Unknown Location",
            "salary": salary_match.group(2).strip() if salary_match else "Not specified",
            "description": text[:1000] + "...", 
            "requirements": [],
            "benefits": [],
            "method": "improved_regex_fallback"
        }

extractor_tool = ExtractorTool()
