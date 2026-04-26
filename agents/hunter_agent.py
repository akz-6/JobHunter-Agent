from JobHunterAgent.agents.base_agent import BaseAgent
from JobHunterAgent.tools.search_tool import search_tool
from JobHunterAgent.tools.dedup_tool import dedup_tool

class HunterAgent(BaseAgent):
    def __init__(self, planner=None):
        super().__init__("HunterAgent", planner)
        self.subscribe("START_SEARCH", self.handle_search)

    async def handle_search(self, payload: dict):
        query = payload.get("query", "Python Developer")
        max_results = payload.get("max_results", 5)
        session_id = payload.get("session_id")
        dry_run = payload.get("dry_run", False)
        
        print(f"[{self.name}] Initiating search for: {query}")
        # Enforcement: use self.act for tool calls
        results = await self.act(search_tool.search_jobs, query, max_results=max_results)
        
        if not results:
            await self.publish("SEARCH_COMPLETE", {"session_id": session_id})
            return

        for res in results:
            url = res['url']
            
            # Step 1: Deterministic URL Filter (deterministic method, wrapping for safety)
            if not await self.act(search_tool.is_valid_job_url, url):
                print(f"[{self.name}] Skipping invalid job URL: {url}")
                continue
                
            # Step 2: Deduplication
            if not await self.act(dedup_tool.is_duplicate, url, res.get('snippet', '')):
                if not dry_run:
                    await self.act(dedup_tool.mark_as_processed, url, res.get('snippet', ''))
                
                # Step 3: Priority Flagging
                res['priority'] = await self.act(search_tool.is_priority_job_url, url)
                if res['priority']:
                    print(f"[{self.name}] Priority source detected: {url}")

                # Enrich payload
                res['session_id'] = session_id
                res['dry_run'] = dry_run
                
                await self.publish("JOB_FOUND", res)
            else:
                print(f"[{self.name}] Filtered duplicate URL: {url}")
        
        # Notify search completion
        await self.publish("SEARCH_COMPLETE", {"session_id": session_id})
