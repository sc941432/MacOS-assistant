"""Diagnosis feature implementation"""

import sys
from typing import Optional
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from macdoctor.core.config import Config
from macdoctor.core.models import Component, IncidentStatus
from macdoctor.features.registry import BaseFeature
from macdoctor.features.diagnosis.orchestrator import Orchestrator

console = Console()


class DiagnosisFeature(BaseFeature):
    """Diagnosis feature for troubleshooting macOS components"""
    
    @property
    def name(self) -> str:
        return "diagnosis"
    
    @property
    def description(self) -> str:
        return "LLM-powered diagnosis and troubleshooting for macOS components"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    def register_cli_commands(self, cli_group):
        """Register CLI commands for diagnosis feature"""
        
        @cli_group.command(name="diagnose")
        @click.argument('component', type=click.Choice(['bluetooth', 'wifi', 'network', 'system', 'process', 'app']))
        @click.option('--process', '-p', help='Process/App name (required for process/app component)')
        @click.option('--symptom', '-s', help='Describe what you\'re seeing (optional)')
        @click.option('--verbose', '-v', is_flag=True, help='Show detailed evidence and LLM prompt')
        @click.option('--save-debug', is_flag=True, help='Save debug info to file in incident directory')
        def diagnose(component: str, process: Optional[str], symptom: Optional[str], verbose: bool, save_debug: bool):
            """Diagnose a system component or application"""
            # Validate config when actually running
            try:
                Config.validate()
            except ValueError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
            
            try:
                if component == 'process' or component == 'app':
                    if not process:
                        console.print("[red]Error: --process is required for process/app diagnosis[/red]")
                        console.print("[yellow]Examples:[/yellow]")
                        console.print("  macdoctor diagnose app --process Safari")
                        console.print("  macdoctor diagnose app --process 'Google Chrome'")
                        sys.exit(1)
                    comp = Component.PROCESS
                elif component == 'system':
                    comp = Component.SYSTEM
                else:
                    comp = Component(component)
                
                orchestrator = Orchestrator()
                
                if not symptom:
                    console.print("\n[dim]Describe what you're seeing (optional, press Enter to skip):[/dim]")
                    symptom = input().strip() or None
                
                incident = orchestrator.start_diagnosis(comp, symptom, process, verbose=verbose, save_debug=save_debug)
                _display_diagnosis(incident, orchestrator)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                sys.exit(1)
        
        @cli_group.command(name="incidents")
        def incidents_cmd():
            """List all incidents"""
            try:
                orchestrator = Orchestrator()
                incidents_list = orchestrator.store.list_incidents()
                
                if not incidents_list:
                    console.print("[yellow]No incidents found[/yellow]")
                    return
                
                table = Table(title="Incidents", box=box.ROUNDED)
                table.add_column("ID", style="cyan")
                table.add_column("Component", style="magenta")
                table.add_column("Status", style="green")
                table.add_column("Created", style="dim")
                table.add_column("Last Update", style="dim")
                
                for inc in incidents_list:
                    status_color = {
                        IncidentStatus.ONGOING: "yellow",
                        IncidentStatus.RESOLVED: "green",
                        IncidentStatus.ABANDONED: "red"
                    }.get(inc.status, "white")
                    
                    table.add_row(
                        inc.id,
                        inc.component.value,
                        f"[{status_color}]{inc.status.value}[/{status_color}]",
                        inc.created_at.strftime("%Y-%m-%d %H:%M"),
                        inc.last_update.strftime("%Y-%m-%d %H:%M")
                    )
                
                console.print(table)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
        
        @cli_group.command(name="open")
        @click.argument('incident_id')
        def open_cmd(incident_id: str):
            """Open and continue an existing incident"""
            try:
                orchestrator = Orchestrator()
                incident = orchestrator.store.get_incident(incident_id)
                
                if not incident:
                    console.print(f"[red]Incident not found: {incident_id}[/red]")
                    sys.exit(1)
                
                console.print(f"\n[green]Opened incident: {incident_id}[/green]")
                _display_diagnosis(incident, orchestrator)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
        
        @cli_group.command(name="resolve")
        @click.argument('incident_id')
        def resolve_cmd(incident_id: str):
            """Mark an incident as resolved"""
            try:
                orchestrator = Orchestrator()
                incident = orchestrator.store.get_incident(incident_id)
                
                if not incident:
                    console.print(f"[red]Incident not found: {incident_id}[/red]")
                    sys.exit(1)
                
                incident = orchestrator.store.update_status(incident, IncidentStatus.RESOLVED)
                console.print(f"[green]Incident {incident_id} marked as resolved[/green]")
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
        
        @cli_group.command(name="show")
        @click.argument('incident_id')
        @click.option('--json', is_flag=True, help='Output as JSON')
        def show_cmd(incident_id: str, json: bool):
            """Show detailed incident information including session memory"""
            try:
                orchestrator = Orchestrator()
                incident = orchestrator.store.get_incident(incident_id)
                
                if not incident:
                    console.print(f"[red]Incident not found: {incident_id}[/red]")
                    sys.exit(1)
                
                if json:
                    import json as json_lib
                    output = incident.model_dump(mode='json', default=str)
                    print(json_lib.dumps(output, indent=2, default=str))
                else:
                    _show_incident_details(incident)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                sys.exit(1)


def _display_diagnosis(incident, orchestrator: Orchestrator):
    """Display diagnosis and handle user interaction"""
    from macdoctor.core.models import Diagnosis
    
    latest_diagnosis = None
    for entry in reversed(incident.history):
        if entry.type == "diagnosis":
            latest_diagnosis = Diagnosis(**entry.data)
            break
    
    if not latest_diagnosis:
        console.print("[yellow]No diagnosis available[/yellow]")
        return
    
    console.print("\n" + "="*60)
    console.print(Panel(
        f"[bold]{latest_diagnosis.summary}[/bold]\n\n"
        f"Confidence: [cyan]{latest_diagnosis.confidence:.0%}[/cyan]",
        title="Diagnosis",
        border_style="blue"
    ))
    
    if latest_diagnosis.probable_causes:
        console.print("\n[bold]Probable Causes:[/bold]")
        for i, cause in enumerate(latest_diagnosis.probable_causes, 1):
            console.print(f"  {i}. {cause}")
    
    if latest_diagnosis.commands:
        console.print("\n[bold]Suggested Actions:[/bold]")
        table = Table(box=box.SIMPLE)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Action", style="white")
        table.add_column("Risk", style="yellow")
        table.add_column("Command", style="dim")
        
        for i, cmd in enumerate(latest_diagnosis.commands, 1):
            risk_color = {
                "low": "green",
                "medium": "yellow",
                "high": "red"
            }.get(cmd.get("danger_level", "medium"), "white")
            
            table.add_row(
                str(i),
                cmd.get("label", "Unknown"),
                f"[{risk_color}]{cmd.get('danger_level', 'medium').upper()}[/{risk_color}]",
                cmd.get("command", "")[:60] + ("..." if len(cmd.get("command", "")) > 60 else "")
            )
        
        console.print(table)
        
        console.print("\n[bold]Choose an action:[/bold]")
        console.print("  [dim]Enter number to execute, 'r' to re-analyze, 'q' to quit[/dim]")
        choice = input("Choice: ").strip()
        
        if choice.lower() == 'q':
            console.print("[yellow]Exiting...[/yellow]")
            return
        elif choice.lower() == 'r':
            console.print("\n🔄 Re-analyzing...")
            incident = orchestrator.continue_diagnosis(incident, collect_fresh=True)
            _display_diagnosis(incident, orchestrator)
        elif choice.isdigit():
            idx = int(choice) - 1
            execution = orchestrator.execute_action(incident, idx)
            
            if execution:
                console.print("\n[dim]Continue troubleshooting? (y/n):[/dim] ", end="")
                cont = input().strip().lower()
                if cont in ['y', 'yes']:
                    incident = orchestrator.store.get_incident(incident.id)
                    _display_diagnosis(incident, orchestrator)
        else:
            console.print("[yellow]Invalid choice[/yellow]")
    else:
        console.print("\n[yellow]No suggested actions available[/yellow]")
    
    if latest_diagnosis.manual_steps:
        console.print("\n[bold]Manual Steps:[/bold]")
        for i, step in enumerate(latest_diagnosis.manual_steps, 1):
            console.print(f"  {i}. {step}")


def _show_incident_details(incident):
    """Display detailed incident information"""
    from rich.panel import Panel
    
    console.print("\n" + "="*70)
    console.print(Panel(
        f"[bold]Incident ID:[/bold] {incident.id}\n"
        f"[bold]Component:[/bold] {incident.component.value}\n"
        f"[bold]Status:[/bold] {incident.status.value}\n"
        f"[bold]Created:[/bold] {incident.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"[bold]Last Update:[/bold] {incident.last_update.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"[bold]Symptom:[/bold] {incident.symptom or 'Not specified'}",
        title="Incident Information",
        border_style="blue"
    ))
    
    if incident.history:
        console.print(f"\n[bold cyan]Session Memory ({len(incident.history)} entries):[/bold cyan]")
        
        for i, entry in enumerate(incident.history, 1):
            timestamp = entry.timestamp.strftime('%Y-%m-%d %H:%M:%S')
            
            if entry.type == "evidence":
                console.print(f"\n[bold yellow][{i}] Evidence Collection[/bold yellow] - {timestamp}")
                data = entry.data
                console.print(f"  Filters: {data.get('filters', {})}")
                patterns = data.get('patterns', [])
                if patterns:
                    console.print(f"  Patterns found: {len(patterns)}")
            
            elif entry.type == "diagnosis":
                console.print(f"\n[bold green][{i}] Diagnosis[/bold green] - {timestamp}")
                data = entry.data
                console.print(f"  Summary: {data.get('summary', 'N/A')}")
                console.print(f"  Confidence: {data.get('confidence', 0):.0%}")
            
            elif entry.type == "action_execution":
                console.print(f"\n[bold magenta][{i}] Action Execution[/bold magenta] - {timestamp}")
                data = entry.data
                action = data.get('action', {})
                console.print(f"  Action: {action.get('label', 'Unknown')}")
                console.print(f"  Exit Code: {data.get('exit_code', 'N/A')}")
    
    from macdoctor.core.config import Config
    file_path = Config.INCIDENTS_DIR / f"{incident.id}.json"
    console.print(f"\n[dim]Incident file: {file_path}[/dim]")

