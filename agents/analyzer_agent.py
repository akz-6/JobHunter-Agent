from JobHunterAgent.agents.base_agent import BaseAgent
from JobHunterAgent.tools.browser_tool import browser_tool
from JobHunterAgent.tools.extractor_tool import extractor_tool

class AnalyzerAgent(BaseAgent):
    def __init__(self, planner=None):
        super().__init__("AnalyzerAgent", planner)
        self.subscribe("JOB_FOUND", self.handle_extraction)

    async def handle_extraction(self, payload: dict):
        url = payload.get("url")
        session_id = payload.get("session_id")
        dry_run = payload.get("dry_run", False)
        
        print(f"[{self.name}] Analyzing content from: {url}")
        
        # Enforcement: use self.act for tool calls
        html_content = await self.act(browser_tool.fetch_page_content, url)
        
        if html_content:
            # Extract structured job fields (LLM + Regex fallback)
            extracted_data = await self.act(extractor_tool.extract_job_data, html_content)
            
            if not extracted_data:
                print(f"[{self.name}] Extraction tool returned no data for {url}")
                return

            # Reconstruct payload
            extracted_data['url'] = url
            extracted_data['job_id'] = f"job_{hash(url)}"
            extracted_data['session_id'] = session_id
            extracted_data['dry_run'] = dry_run
            
            # Emit event for scoring
            await self.publish("JOB_EXTRACTED", extracted_data)
        else:
            print(f"[{self.name}] Failed to retrieve content for {url}")
