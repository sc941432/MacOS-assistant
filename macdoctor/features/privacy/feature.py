"""Privacy feature implementation"""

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
from macdoctor.features.privacy.orchestrator import PrivacyOrchestrator

console = Console()


class PrivacyFeature(BaseFeature):
    """Privacy feature for auditing and managing macOS privacy settings"""
    
    @property
    def name(self) -> str:
        return "privacy"
    
    @property
    def description(self) -> str:
        return "Privacy & Permissions Copilot - Audit and manage app permissions, background items, and privacy settings"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    def register_cli_commands(self, cli_group):
        """Register CLI commands for privacy feature"""
        
        privacy_group = click.Group(name="privacy", help="Privacy & Permissions Copilot")
        cli_group.add_command(privacy_group)
        
        @privacy_group.command(name="audit")
        @click.option('--backend', type=click.Choice(['openai', 'local']), default='openai', help='LLM backend to use')
        @click.option('--local-command', help='Command for local backend (e.g., "ollama run llama2")')
        @click.option('--verbose', '-v', is_flag=True, help='Show detailed evidence')
        def audit(backend: str, local_command: Optional[str], verbose: bool):
            """Run a full privacy audit"""
            try:
                Config.validate(require_openai=(backend == "openai"))
            except ValueError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
            
            try:
                backend_config = None
                if backend == "local":
                    if not local_command:
                        console.print("[red]Error: --local-command is required for local backend[/red]")
                        sys.exit(1)
                    backend_config = {"command": local_command.split()}
                
                orchestrator = PrivacyOrchestrator(backend=backend, backend_config=backend_config)
                incident = orchestrator.start_audit(verbose=verbose)
                _display_privacy_audit(incident, orchestrator)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                sys.exit(1)
        
        @privacy_group.command(name="app")
        @click.argument('app_name')
        @click.option('--backend', type=click.Choice(['openai', 'local']), default='openai', help='LLM backend to use')
        @click.option('--local-command', help='Command for local backend')
        @click.option('--verbose', '-v', is_flag=True, help='Show detailed evidence')
        def app_cmd(app_name: str, backend: str, local_command: Optional[str], verbose: bool):
            """Analyze privacy for a specific app"""
            try:
                Config.validate(require_openai=(backend == "openai"))
            except ValueError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
            
            try:
                backend_config = None
                if backend == "local":
                    if not local_command:
                        console.print("[red]Error: --local-command is required for local backend[/red]")
                        sys.exit(1)
                    backend_config = {"command": local_command.split()}
                
                orchestrator = PrivacyOrchestrator(backend=backend, backend_config=backend_config)
                incident = orchestrator.analyze_app(app_name, verbose=verbose)
                _display_privacy_app(incident, orchestrator)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                sys.exit(1)
        
        @privacy_group.command(name="background")
        @click.option('--backend', type=click.Choice(['openai', 'local']), default='openai', help='LLM backend to use')
        @click.option('--local-command', help='Command for local backend')
        @click.option('--verbose', '-v', is_flag=True, help='Show detailed evidence')
        def background_cmd(backend: str, local_command: Optional[str], verbose: bool):
            """Analyze background and login items"""
            try:
                Config.validate(require_openai=(backend == "openai"))
            except ValueError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
            
            try:
                backend_config = None
                if backend == "local":
                    if not local_command:
                        console.print("[red]Error: --local-command is required for local backend[/red]")
                        sys.exit(1)
                    backend_config = {"command": local_command.split()}
                
                orchestrator = PrivacyOrchestrator(backend=backend, backend_config=backend_config)
                incident = orchestrator.analyze_background(verbose=verbose)
                _display_privacy_background(incident, orchestrator)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                sys.exit(1)
        
        @privacy_group.command(name="harden")
        @click.option('--backend', type=click.Choice(['openai', 'local']), default='openai', help='LLM backend to use')
        @click.option('--local-command', help='Command for local backend')
        @click.option('--verbose', '-v', is_flag=True, help='Show detailed evidence')
        def harden_cmd(backend: str, local_command: Optional[str], verbose: bool):
            """Get privacy hardening recommendations"""
            try:
                Config.validate(require_openai=(backend == "openai"))
            except ValueError as e:
                console.print(f"[red]Error: {e}[/red]")
                sys.exit(1)
            
            try:
                backend_config = None
                if backend == "local":
                    if not local_command:
                        console.print("[red]Error: --local-command is required for local backend[/red]")
                        sys.exit(1)
                    backend_config = {"command": local_command.split()}
                
                orchestrator = PrivacyOrchestrator(backend=backend, backend_config=backend_config)
                incident = orchestrator.harden(verbose=verbose)
                _display_privacy_harden(incident, orchestrator)
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                sys.exit(1)
        
        @privacy_group.command(name="incident")
        @click.argument('incident_id')
        def incident_cmd(incident_id: str):
            """Re-open an existing privacy incident"""
            try:
                orchestrator = PrivacyOrchestrator()
                incident = orchestrator.store.get_incident(incident_id)
                
                if not incident:
                    console.print(f"[red]Incident not found: {incident_id}[/red]")
                    sys.exit(1)
                
                if incident.component != Component.PRIVACY:
                    console.print(f"[red]Incident is not a privacy incident[/red]")
                    sys.exit(1)
                
                console.print(f"\n[green]Opened privacy incident: {incident_id}[/green]")
                
                # Determine which display function to use based on incident type
                for entry in reversed(incident.history):
                    if entry.type == "evidence":
                        filters = entry.data.get("filters", {})
                        incident_type = filters.get("type", "audit")
                        
                        if incident_type == "app_analysis":
                            _display_privacy_app(incident, orchestrator)
                        elif incident_type == "background_analysis":
                            _display_privacy_background(incident, orchestrator)
                        elif incident_type == "harden":
                            _display_privacy_harden(incident, orchestrator)
                        else:
                            _display_privacy_audit(incident, orchestrator)
                        break
                
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                sys.exit(1)


def _display_privacy_audit(incident, orchestrator: PrivacyOrchestrator):
    """Display privacy audit results"""
    latest_diagnosis = None
    for entry in reversed(incident.history):
        if entry.type == "diagnosis":
            latest_diagnosis = entry.data
            break
    
    if not latest_diagnosis:
        console.print("[yellow]No diagnosis available[/yellow]")
        return
    
    console.print("\n" + "="*60)
    console.print(Panel(
        f"[bold]{latest_diagnosis.get('summary', 'No summary available')}[/bold]",
        title="Privacy Audit Summary",
        border_style="blue"
    ))
    
    risk_items = latest_diagnosis.get("risk_items", [])
    if risk_items:
        console.print("\n[bold]Risk Items:[/bold]")
        
        for i, risk_item in enumerate(risk_items, 1):
            severity = risk_item.get("severity", "medium")
            severity_color = {
                "low": "green",
                "medium": "yellow",
                "high": "red"
            }.get(severity, "white")
            
            console.print(f"\n[{severity_color}]{i}. {risk_item.get('label', 'Unknown')} ({severity.upper()})[/{severity_color}]")
            console.print(f"   Kind: {risk_item.get('kind', 'unknown')}")
            console.print(f"   Why: {risk_item.get('why_risky', 'N/A')}")
            
            actions = risk_item.get("suggested_actions", [])
            if actions:
                console.print(f"   Suggested actions: {len(actions)}")
                for j, action in enumerate(actions, 1):
                    danger = action.get("danger_level", "medium")
                    danger_color = {
                        "low": "green",
                        "medium": "yellow",
                        "high": "red"
                    }.get(danger, "white")
                    console.print(f"     {j}. [{danger_color}]{action.get('label', 'Unknown')} ({danger.upper()})[/{danger_color}]")
    
    # Show action menu
    all_actions = []
    for risk_item in risk_items:
        all_actions.extend(risk_item.get("suggested_actions", []))
    
    if all_actions:
        console.print("\n[bold]Choose an action:[/bold]")
        console.print("  [dim]Enter number to execute, 'q' to quit[/dim]")
        choice = input("Choice: ").strip()
        
        if choice.lower() == 'q':
            console.print("[yellow]Exiting...[/yellow]")
            return
        elif choice.isdigit():
            idx = int(choice) - 1
            execution = orchestrator.execute_action(incident, idx)
            
            if execution:
                console.print("\n[dim]Continue? (y/n):[/dim] ", end="")
                cont = input().strip().lower()
                if cont in ['y', 'yes']:
                    incident = orchestrator.store.get_incident(incident.id)
                    _display_privacy_audit(incident, orchestrator)
    else:
        console.print("\n[yellow]No suggested actions available[/yellow]")


def _display_privacy_app(incident, orchestrator: PrivacyOrchestrator):
    """Display single app analysis"""
    latest_diagnosis = None
    for entry in reversed(incident.history):
        if entry.type == "diagnosis":
            latest_diagnosis = entry.data
            break
    
    if not latest_diagnosis:
        console.print("[yellow]No diagnosis available[/yellow]")
        return
    
    console.print("\n" + "="*60)
    console.print(Panel(
        f"[bold]{latest_diagnosis.get('summary', 'No summary available')}[/bold]\n\n"
        f"App: [cyan]{latest_diagnosis.get('app_name', 'Unknown')}[/cyan]\n"
        f"Bundle ID: [cyan]{latest_diagnosis.get('bundle_id', 'Unknown')}[/cyan]",
        title="App Privacy Analysis",
        border_style="blue"
    ))
    
    if latest_diagnosis.get("permissions_explanation"):
        console.print(f"\n[bold]Permissions Explanation:[/bold]")
        console.print(latest_diagnosis["permissions_explanation"])
    
    risk_items = latest_diagnosis.get("risk_items", [])
    if risk_items:
        console.print("\n[bold]Risk Items:[/bold]")
        for risk_item in risk_items:
            actions = risk_item.get("suggested_actions", [])
            if actions:
                console.print(f"\n  {risk_item.get('label', 'Unknown')}")
                console.print(f"  Why: {risk_item.get('why_risky', 'N/A')}")
                console.print(f"  Suggested actions: {len(actions)}")
    
    # Show action menu
    all_actions = []
    for risk_item in risk_items:
        all_actions.extend(risk_item.get("suggested_actions", []))
    
    if all_actions:
        console.print("\n[bold]Choose an action:[/bold]")
        console.print("  [dim]Enter number to execute, 'q' to quit[/dim]")
        choice = input("Choice: ").strip()
        
        if choice.lower() == 'q':
            return
        elif choice.isdigit():
            idx = int(choice) - 1
            execution = orchestrator.execute_action(incident, idx)
            
            if execution:
                console.print("\n[dim]Continue? (y/n):[/dim] ", end="")
                cont = input().strip().lower()
                if cont in ['y', 'yes']:
                    incident = orchestrator.store.get_incident(incident.id)
                    _display_privacy_app(incident, orchestrator)


def _display_privacy_background(incident, orchestrator: PrivacyOrchestrator):
    """Display background items analysis"""
    latest_diagnosis = None
    for entry in reversed(incident.history):
        if entry.type == "diagnosis":
            latest_diagnosis = entry.data
            break
    
    if not latest_diagnosis:
        console.print("[yellow]No diagnosis available[/yellow]")
        return
    
    console.print("\n" + "="*60)
    console.print(Panel(
        f"[bold]{latest_diagnosis.get('summary', 'No summary available')}[/bold]",
        title="Background Items Analysis",
        border_style="blue"
    ))
    
    items = latest_diagnosis.get("items", [])
    if items:
        console.print("\n[bold]Background Items:[/bold]")
        for item in items:
            necessary = item.get("necessary", True)
            necessary_text = "[green]Necessary[/green]" if necessary else "[yellow]Optional[/yellow]"
            console.print(f"\n  {item.get('label', 'Unknown')} - {necessary_text}")
            console.print(f"  Explanation: {item.get('explanation', 'N/A')}")
            
            actions = item.get("suggested_actions", [])
            if actions:
                console.print(f"  Suggested actions: {len(actions)}")
    
    # Show action menu
    all_actions = []
    action_map = {}  # Map action index to (item_index, action_index)
    action_counter = 0
    
    for item_idx, item in enumerate(items):
        item_actions = item.get("suggested_actions", [])
        for action_idx, action in enumerate(item_actions):
            all_actions.append(action)
            action_map[action_counter] = (item_idx, action_idx)
            action_counter += 1
    
    if all_actions:
        console.print("\n[bold]Choose an action:[/bold]")
        console.print("  [dim]Enter number to execute, 'q' to quit[/dim]")
        choice = input("Choice: ").strip()
        
        if choice.lower() == 'q':
            return
        elif choice.isdigit():
            idx = int(choice) - 1
            execution = orchestrator.execute_action(incident, idx)
            
            if execution:
                console.print("\n[dim]Continue? (y/n):[/dim] ", end="")
                cont = input().strip().lower()
                if cont in ['y', 'yes']:
                    incident = orchestrator.store.get_incident(incident.id)
                    _display_privacy_background(incident, orchestrator)


def _display_privacy_harden(incident, orchestrator: PrivacyOrchestrator):
    """Display hardening recommendations"""
    latest_diagnosis = None
    for entry in reversed(incident.history):
        if entry.type == "diagnosis":
            latest_diagnosis = entry.data
            break
    
    if not latest_diagnosis:
        console.print("[yellow]No diagnosis available[/yellow]")
        return
    
    console.print("\n" + "="*60)
    console.print(Panel(
        f"[bold]{latest_diagnosis.get('summary', 'No summary available')}[/bold]",
        title="Privacy Hardening Recommendations",
        border_style="blue"
    ))
    
    recommendations = latest_diagnosis.get("recommendations", [])
    if recommendations:
        console.print("\n[bold]Recommendations:[/bold]")
        table = Table(box=box.SIMPLE)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Setting", style="white")
        table.add_column("Current", style="yellow")
        table.add_column("Recommended", style="green")
        table.add_column("Risk", style="yellow")
        
        for i, rec in enumerate(recommendations, 1):
            danger = rec.get("danger_level", "low")
            danger_color = {
                "low": "green",
                "medium": "yellow",
                "high": "red"
            }.get(danger, "white")
            
            table.add_row(
                str(i),
                rec.get("setting", "Unknown"),
                rec.get("current_value", "N/A"),
                rec.get("recommended_value", "N/A"),
                f"[{danger_color}]{danger.upper()}[/{danger_color}]"
            )
        
        console.print(table)
        
        console.print("\n[bold]Choose a recommendation:[/bold]")
        console.print("  [dim]Enter number to execute, 'q' to quit[/dim]")
        choice = input("Choice: ").strip()
        
        if choice.lower() == 'q':
            return
        elif choice.isdigit():
            idx = int(choice) - 1
            execution = orchestrator.execute_action(incident, idx)
            
            if execution:
                console.print("\n[dim]Continue? (y/n):[/dim] ", end="")
                cont = input().strip().lower()
                if cont in ['y', 'yes']:
                    incident = orchestrator.store.get_incident(incident.id)
                    _display_privacy_harden(incident, orchestrator)
    else:
        console.print("\n[yellow]No recommendations available[/yellow]")

