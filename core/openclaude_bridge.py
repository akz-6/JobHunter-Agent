import json
from JobHunterAgent.core.lm_client import lm_client

class OpenClaudeBridge:
    def __init__(self):
        self.client = lm_client

    def plan(self, task: str):
        """Generates a structured plan for a given task."""
        system_prompt = "You are a planning agent. Output your plan strictly in JSON format with 'steps' and 'estimated_difficulty'."
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Plan this task: {task}"}
        ]
        response = self.client.call_llm(messages, json_mode=True)
        return self._parse_json(response)

    def reason(self, context: str):
        """Reasons through a given context to provide insights."""
        system_prompt = "You are a reasoning agent. Provide an analysis in JSON format with 'analysis', 'pros', and 'cons'."
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Reason through this: {context}"}
        ]
        response = self.client.call_llm(messages, json_mode=True)
        return self._parse_json(response)

    def extract_structured(self, prompt: str, schema: dict):
        """Extracts information from a prompt based on a provided schema."""
        system_prompt = f"Extract structured data in JSON according to this schema: {json.dumps(schema)}"
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        response = self.client.call_llm(messages, json_mode=True)
        return self._parse_json(response)

    def _parse_json(self, response_data):
        """Helper to safely handle JSON from various LLM output formats."""
        if isinstance(response_data, (dict, list)):
            return response_data
            
        if not isinstance(response_data, str):
            return {"error": "Invalid response type", "raw": str(response_data)}

        try:
            # Attempt to find JSON block if it's wrapped in markdown
            clean_text = response_data.strip()
            if "```json" in clean_text:
                clean_text = clean_text.split("```json")[1].split("```")[0].strip()
            elif "```" in clean_text:
                clean_text = clean_text.split("```")[1].split("```")[0].strip()
            
            return json.loads(clean_text)
        except json.JSONDecodeError as e:
            print(f"[OpenClaudeBridge] Error parsing JSON: {e}")
            return {"error": "Failed to parse JSON", "raw": response_data}

open_claude = OpenClaudeBridge()
