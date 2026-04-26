import asyncio
import argparse
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from JobHunterAgent.core.orchestrator import orchestrator
from JobHunterAgent.memory.db import db
from JobHunterAgent.config.settings import settings

console = Console()

def show_status():
    """Checks the health of the system (LM Studio connection)."""
    import requests
    console.print(Panel("[bold blue]JobHunter Agent - System Status[/bold blue]"))
    
    # Check LM Studio
    try:
        response = requests.get(f"{settings.LM_STUDIO_URL}/models", timeout=5)
        if response.status_code == 200:
            console.print("[green]✔ LM Studio:[/green] Connected and responding.")
        else:
            console.print(f"[yellow]! LM Studio:[/yellow] Responded with {response.status_code}.")
    except Exception as e:
        console.print(f"[red]✘ LM Studio:[/red] Unreachable at {settings.LM_STUDIO_URL}. ({e})")
    
    # DB Info
    last_session = db.get_last_session_id()
    console.print(f"[blue]✔ Database:[/blue] Active. Last Session ID: {last_session}")

def show_history():
    """Lists the history of recent job hunting sessions."""
    history = db.get_history(limit=10)
    if not history:
        console.print("[yellow]No history found.[/yellow]")
        return

    table = Table(title="Recent JobHunter Sessions")
    table.add_column("Session ID", style="cyan")
    table.add_column("Start Time", style="green")
    table.add_column("Status", style="magenta")
    
    for entry in history:
        table.add_row(entry['session_id'], entry['start_time'], entry['status'])
    
    console.print(table)

def show_report(last=False, session_id=None):
    """Displays a job report for a specific session or the latest one."""
    target_id = session_id
    if last:
        target_id = db.get_last_session_id()
    
    if not target_id:
        console.print("[red]No session ID found for reporting.[/red]")
        return
    
    jobs = db.get_session_jobs(target_id)
    if not jobs:
        console.print(f"[yellow]No jobs found for session {target_id}.[/yellow]")
        return

    table = Table(title=f"Report for Session: {target_id}")
    table.add_column("Score", justify="right", style="bold green")
    table.add_column("Job Title", style="cyan")
    table.add_column("Company", style="magenta")
    table.add_column("Location", style="yellow")
    
    for j in jobs:
        table.add_row(f"{j['score']:.1f}", j['title'], j['company'], j['location'])
    
    console.print(table)

async def run_hunt(query, max_results, dry_run):
    """Triggers a new job hunt via the orchestrator."""
    await orchestrator.run(query=query, max_results=max_results, dry_run=dry_run)

def main():
    parser = argparse.ArgumentParser(description="JobHunter Agent - Multi-Agent Job Search CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Run command
    run_parser = subparsers.add_parser("run", help="Start a new job hunt")
    run_parser.add_argument("--query", default="Python Backend Developer Berlin", help="Job search query")
    run_parser.add_argument("--max", type=int, default=2, help="Max results to fetch")
    run_parser.add_argument("--dry-run", action="store_true", help="Discovery only, no scoring or DB")

    # Status command
    subparsers.add_parser("status", help="Check system health")

    # History command
    subparsers.add_parser("history", help="Show past sessions")

    # Report command
    report_parser = subparsers.add_parser("report", help="Show job report")
    report_parser.add_argument("--last", action="store_true", help="Show report for the latest session")
    report_parser.add_argument("--id", help="Show report for a specific session ID")

    args = parser.parse_args()

    if args.command == "run":
        asyncio.run(run_hunt(args.query, args.max, args.dry_run))
    elif args.command == "status":
        show_status()
    elif args.command == "history":
        show_history()
    elif args.command == "report":
        show_report(last=args.last, session_id=args.id)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
