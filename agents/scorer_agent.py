from JobHunterAgent.agents.base_agent import BaseAgent
from JobHunterAgent.tools.scorer_tool import scorer_tool
from JobHunterAgent.memory.db import db
from JobHunterAgent.memory.rag_manager import rag_manager

class ScorerAgent(BaseAgent):
    def __init__(self, planner=None):
        super().__init__("ScorerAgent", planner)
        self.subscribe("JOB_EXTRACTED", self.handle_scoring)

    async def handle_scoring(self, payload: dict):
        dry_run = payload.get('dry_run', False)
        if dry_run:
            print(f"[{self.name}] [DRY RUN] Skipping scoring for: {payload.get('title')}")
            await self.publish("JOB_SCORED", payload)
            return

        print(f"[{self.name}] Evaluating job: {payload.get('title', 'Unknown')}")
        
        session_id = payload.get('session_id')
        
        # Enforcement: use self.act for tool and memory calls
        score = await self.act(scorer_tool.score_job, payload)
        payload['score'] = score or 0.0
        
        # Save structured and scored job to database
        await self.act(db.save_job, payload, session_id)
        
        # Update RAG context for future jobs
        await self.act(rag_manager.add_job, payload)
        
        await self.publish("JOB_SCORED", payload)
