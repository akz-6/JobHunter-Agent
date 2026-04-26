import re
import json
from typing import Dict, List, Union, Any, Optional
from JobHunterAgent.memory.rag_manager import rag_manager
from JobHunterAgent.core.openclaude_bridge import open_claude

class ScorerTool:
    def __init__(self):
        self.keywords = ["python", "django", "fastapi", "backend", "senior", "developer", "berlin"]

    def normalize_llm_output(self, result: Any) -> Union[Dict, List, None]:
        """Normalize LLM output into a predictable Python object."""
        if result is None:
            return None
            
        print(f"[ScorerTool] Normalizing LLM output type: {type(result)}")
        
        if isinstance(result, dict):
            if "raw" in result and isinstance(result["raw"], str):
                try:
                    clean_text = result["raw"].strip()
                    if "```json" in clean_text:
                        clean_text = clean_text.split("```json")[1].split("```")[0].strip()
                    elif "```" in clean_text:
                        clean_text = clean_text.split("```")[1].split("```")[0].strip()
                    return json.loads(clean_text)
                except json.JSONDecodeError:
                    return result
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

    def score_job(self, job_data: Dict) -> float:
        """Scores a job based on deterministic and semantic (RAG) criteria."""
        # 1. Deterministic Score (Keywords)
        deterministic_score = self._calculate_deterministic_score(job_data)
        
        # 2. Semantic Score (RAG + LLM)
        semantic_score = self._calculate_semantic_score(job_data)
        
        # 3. Final Combined Score (Weighted)
        final_score = (deterministic_score * 0.4) + (semantic_score * 0.6)
        print(f"[ScorerTool] Final Score: {final_score:.2f} (Det: {deterministic_score:.2f}, Sem: {semantic_score:.2f})")
        return round(final_score, 2)

    def _calculate_deterministic_score(self, job_data: Dict) -> float:
        """Simple keyword matching score."""
        text = f"{job_data.get('title', '')} {job_data.get('description', '')}".lower()
        matches = sum(1 for kw in self.keywords if kw in text)
        return min(10.0, (matches / len(self.keywords)) * 10.0)

    def _calculate_semantic_score(self, job_data: Dict) -> float:
        """Uses RAG for context and LLM for nuanced scoring."""
        try:
            # Retrieve similar jobs for context
            context = rag_manager.get_context_for_scoring(job_data)
            
            prompt = f"""
            Score this job vacancy from 0 to 10 based on its relevance for a Python Backend Developer in Berlin.
            
            Context from similar jobs:
            {context}
            
            Job to Score:
            Title: {job_data.get('title')}
            Company: {job_data.get('company')}
            Description: {job_data.get('description')}
            
            Output your response strictly in JSON: {{"score": float, "reasoning": "string"}}
            """
            
            raw_result = open_claude.reason(prompt)
            normalized = self.normalize_llm_output(raw_result)
            
            if normalized is None:
                print("[ScorerTool] Normalization returned None. Returning baseline.")
                return 5.0

            result_dict = None
            if isinstance(normalized, dict):
                if "raw" in normalized:
                    print("[ScorerTool] Attempting heuristic score extraction from raw text...")
                    score_match = re.search(r'"score":\s*(\d+(\.\d+)?)', normalized["raw"])
                    if score_match:
                        return float(score_match.group(1))
                    return 5.0
                result_dict = normalized
            elif isinstance(normalized, list):
                print(f"[ScorerTool] LLM returned a list of {len(normalized)} items. Selecting first.")
                if normalized and isinstance(normalized[0], dict):
                    result_dict = normalized[0]
            
            if result_dict:
                score = result_dict.get("score", 5.0)
                try:
                    return min(10.0, max(0.0, float(score)))
                except (ValueError, TypeError):
                    return 5.0

            return 5.0

        except Exception as e:
            print(f"[ScorerTool] Semantic scoring failed: {e}. Returning baseline.")
            return 5.0

scorer_tool = ScorerTool()
