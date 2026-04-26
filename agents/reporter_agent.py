from JobHunterAgent.agents.base_agent import BaseAgent
from JobHunterAgent.memory.db import db

class ReporterAgent(BaseAgent):
    def __init__(self, planner=None):
        super().__init__("ReporterAgent", planner)
        self.subscribe("GENERATE_REPORT", self.handle_report)

    async def handle_report(self, payload: dict):
        session_id = payload.get("session_id")
        dry_run = payload.get("dry_run", False)
        print(f"[{self.name}] Generating final report for session: {session_id}")
        
        # Enforcement: use self.act for database calls
        jobs = await self.act(db.get_session_jobs, session_id)
        
        print("\n" + "="*50)
        print("                 FINAL JOB REPORT")
        print("="*50)
        
        if dry_run:
            # Diagnostic summary for dry-run
            from JobHunterAgent.core.orchestrator import orchestrator
            print(f"[DRY RUN DIAGNOSTICS]")
            print(f"- Jobs found by Hunter: {orchestrator.jobs_found}")
            print(f"- Jobs analyzed by Analyzer: {orchestrator.jobs_extracted}")
            print(f"- Jobs skipped (errors/duplicate): {orchestrator.jobs_found - orchestrator.jobs_extracted}")
            print(f"- NOTE: Scoring and database persistence are DISABLED in dry-run mode.")
        elif not jobs:
            print("No jobs were found or scored successfully during this session.")
        else:
            for j in sorted(jobs, key=lambda x: x.get('score', 0), reverse=True):
                print(f"★ [{j.get('score', 0):.1f}/10] {j.get('title')} @ {j.get('company')}")
                print(f"  URL: {j.get('job_id')}") # Using job_id which maps to hash(url)
                print("-" * 50)
                
        await self.publish("REPORT_COMPLETE", {"session_id": session_id})
