import asyncio
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
import time

from JobHunterAgent.core.system_state import GlobalState, SystemPhase
from JobHunterAgent.core.task_planner import TaskPlanner
from JobHunterAgent.core.message_bus import message_bus
from JobHunterAgent.agents.hunter_agent import HunterAgent
from JobHunterAgent.agents.analyzer_agent import AnalyzerAgent
from JobHunterAgent.agents.scorer_agent import ScorerAgent
from JobHunterAgent.agents.reporter_agent import ReporterAgent

class Orchestrator:
    def __init__(self):
        self.state = GlobalState()
        self.planner = TaskPlanner(self.state)
        self.bus = message_bus
        self.console = Console()
        
        # Tracking metrics
        self.jobs_found = 0
        self.jobs_extracted = 0
        self.jobs_scored = 0
        self.search_complete = False
        self.report_complete = False
        
        self.start_time = time.time()
        self.last_activity_time = time.time()
        
        self._init_agents()
        self._setup_subscriptions()

    def _init_agents(self):
        """Initializes all agents."""
        self.hunter = HunterAgent(self.planner)
        self.analyzer = AnalyzerAgent(self.planner)
        self.scorer = ScorerAgent(self.planner)
        self.reporter = ReporterAgent(self.planner)

    def _setup_subscriptions(self):
        """Subscribes to all relevant events to monitor progress."""
        self.bus.subscribe("JOB_FOUND", self._on_job_found)
        self.bus.subscribe("SEARCH_COMPLETE", self._on_search_complete)
        self.bus.subscribe("JOB_EXTRACTED", self._on_job_extracted)
        self.bus.subscribe("JOB_SCORED", self._on_job_scored)
        self.bus.subscribe("REPORT_COMPLETE", self._on_report_complete)

    async def _on_job_found(self, payload):
        self.jobs_found += 1
        self.last_activity_time = time.time()

    async def _on_search_complete(self, payload):
        self.search_complete = True
        self.last_activity_time = time.time()
        self.planner.state.transition_to(SystemPhase.EXTRACTION)

    async def _on_job_extracted(self, payload):
        self.jobs_extracted += 1
        self.last_activity_time = time.time()

    async def _on_job_scored(self, payload):
        self.jobs_scored += 1
        self.last_activity_time = time.time()

    async def _on_report_complete(self, payload):
        self.report_complete = True
        self.last_activity_time = time.time()
        self.planner.state.transition_to(SystemPhase.DONE)

    def _generate_status_table(self):
        """Generates a rich table for the live terminal display."""
        table = Table(title=f"JobHunter Agent - Session: {self.state.session_id}")
        table.add_column("Phase", style="cyan")
        table.add_column("Status", style="magenta")
        table.add_column("Metrics", style="green")
        table.add_column("Elapsed", style="yellow")
        
        metrics = f"Found: {self.jobs_found} | Extracted: {self.jobs_extracted} | Scored: {self.jobs_scored}"
        elapsed = f"{time.time() - self.start_time:.1f}s"
        
        table.add_row(
            self.state.current_phase.name,
            "Running" if not self.report_complete else "Complete",
            metrics,
            elapsed
        )
        return table

    async def _monitor_progress(self, dry_run: bool = False):
        """Monitors progress, handles stuck agents, controls phase transitions and updates UI."""
        with Live(self._generate_status_table(), refresh_per_second=4, console=self.console) as live:
            while not self.planner.should_terminate():
                live.update(self._generate_status_table())
                
                current_phase = self.planner.get_current_phase()
                
                # Phase Transition Logic
                if current_phase == SystemPhase.EXTRACTION and self.search_complete:
                    if self.jobs_extracted >= self.jobs_found and self.jobs_found > 0:
                        self.planner.state.transition_to(SystemPhase.SCORING)
                    elif self.jobs_found == 0:
                        self.planner.state.transition_to(SystemPhase.REPORTING)
                        await self.bus.publish("GENERATE_REPORT", {"session_id": self.state.session_id, "dry_run": dry_run})

                elif current_phase == SystemPhase.SCORING:
                    if self.jobs_scored >= self.jobs_extracted and self.jobs_extracted > 0:
                        self.planner.state.transition_to(SystemPhase.REPORTING)
                        await self.bus.publish("GENERATE_REPORT", {"session_id": self.state.session_id, "dry_run": dry_run})

                # Timeout / Stuck agent detection (30 seconds without activity)
                if time.time() - self.last_activity_time > 30 and not self.report_complete:
                    self.console.print("[red]Warning: Pipeline seems stuck. Forcing transition to REPORTING...[/red]")
                    if current_phase in [SystemPhase.INIT, SystemPhase.DISCOVERY, SystemPhase.EXTRACTION, SystemPhase.SCORING]:
                        self.planner.state.transition_to(SystemPhase.REPORTING)
                        await self.bus.publish("GENERATE_REPORT", {"session_id": self.state.session_id, "dry_run": dry_run})
                    self.last_activity_time = time.time()

                await asyncio.sleep(0.5)

    async def run(self, query: str = "Python Backend Developer Berlin", max_results: int = 2, dry_run: bool = False):
        """Starts the message bus and kicks off the orchestration process."""
        import sqlite3
        from contextlib import closing
        from JobHunterAgent.config.settings import settings
        
        # Save session to DB
        with closing(sqlite3.connect(settings.DB_PATH)) as conn:
            with conn:
                conn.execute("INSERT INTO sessions (session_id, status) VALUES (?, ?)", (self.state.session_id, "RUNNING"))
                conn.commit()
            
        self.bus.start()
        
        if dry_run:
            self.console.print(Panel("[bold yellow]DRY RUN MODE: Jobs will be searched and extracted, but NOT scored or persisted.[/bold yellow]"))
        
        # Start execution
        self.planner.state.transition_to(SystemPhase.DISCOVERY)
        await self.bus.publish("START_SEARCH", {
            "query": query, 
            "max_results": max_results, 
            "session_id": self.state.session_id,
            "dry_run": dry_run
        })
        
        # Monitor until DONE
        await self._monitor_progress(dry_run=dry_run)
        
        self.console.print(Panel(f"[bold green]Session {self.state.session_id} Completed Successfully![/bold green]"))

orchestrator = Orchestrator()
