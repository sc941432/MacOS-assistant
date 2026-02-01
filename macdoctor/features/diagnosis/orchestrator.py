"""Core orchestrator for MacDoctor"""

from datetime import datetime
from typing import Dict, Optional
from macdoctor.features.diagnosis.collector import LogCollector
from macdoctor.features.diagnosis.compressor import EvidenceCompressor
from macdoctor.features.diagnosis.executor import Executor
from macdoctor.features.diagnosis.incident_store import IncidentStore
from macdoctor.features.diagnosis.llm_service import LLMService
from macdoctor.core.models import (
    Component, Incident, EvidenceSnapshot, Diagnosis, ActionExecution
)
from macdoctor.core.config import Config


class Orchestrator:
    """Main orchestrator for diagnosis workflow"""
    
    def __init__(self):
        self.collector = LogCollector(time_window_minutes=Config.DEFAULT_TIME_WINDOW_MINUTES)
        self.compressor = EvidenceCompressor(
            max_lines=Config.MAX_LOG_LINES,
            max_pattern_samples=Config.MAX_PATTERN_SAMPLES
        )
        self.store = IncidentStore()
        self.llm = LLMService()
        self.executor = Executor()
    
    def start_diagnosis(
        self, component: Component, symptom: Optional[str] = None,
        process_name: Optional[str] = None, verbose: bool = False,
        save_debug: bool = False
    ) -> Incident:
        """Start a new diagnosis"""
        # Create incident
        incident = self.store.create_incident(component, symptom)
        
        # Collect evidence
        print(f"🔍 Collecting evidence for {component.value}...")
        logs, status = self.collector.collect_for_component(component, process_name)
        
        # Show collected data if verbose
        if verbose:
            self._show_collected_evidence(logs, status)
        
        # Compress evidence
        print("📦 Compressing evidence...")
        compressed = self.compressor.compress(logs, status)
        
        # Show compressed data if verbose
        if verbose:
            self._show_compressed_evidence(compressed)
        
        # Store evidence snapshot
        evidence_snapshot = EvidenceSnapshot(
            timestamp=datetime.now(),
            filters={
                "component": component.value,
                "process_name": process_name,
                "time_window_minutes": Config.DEFAULT_TIME_WINDOW_MINUTES
            },
            patterns=compressed.get("patterns", []),
            snippet_tail="\n".join(compressed.get("sample_lines", [])[-10:]),
            status_snapshots=compressed.get("status_snapshots", {})
        )
        incident = self.store.add_evidence(incident, evidence_snapshot)
        
        # Get diagnosis
        print("🤖 Analyzing with LLM...")
        
        # Build prompt (needed for verbose display and debug saving)
        prompt = self.llm._build_prompt(incident, compressed)
        
        # Show LLM prompt if verbose
        if verbose:
            self._show_llm_prompt(prompt)
        
        diagnosis = self.llm.diagnose(incident, compressed)
        
        # Save debug info if requested
        if save_debug:
            self._save_debug_info(incident, logs, status, compressed, prompt)
        
        incident = self.store.add_diagnosis(incident, diagnosis)
        
        return incident
    
    def _show_collected_evidence(self, logs: str, status: Dict[str, str]):
        """Display collected evidence in verbose mode"""
        from rich.console import Console
        from rich.panel import Panel
        from rich.syntax import Syntax
        
        console = Console()
        
        console.print("\n[bold cyan]📋 Collected Evidence:[/bold cyan]")
        
        # Show logs
        console.print("\n[bold]Logs (first 100 lines):[/bold]")
        log_lines_list = logs.split('\n')
        log_lines = log_lines_list[:100]
        log_preview = '\n'.join(log_lines)
        if len(log_lines_list) > 100:
            remaining = len(log_lines_list) - 100
            log_preview += f"\n... ({remaining} more lines)"
        
        console.print(Panel(
            log_preview,
            title="Raw Logs",
            border_style="blue"
        ))
        
        # Show status snapshots
        console.print("\n[bold]Status Snapshots:[/bold]")
        for key, value in status.items():
            console.print(f"\n[bold yellow]{key}:[/bold yellow]")
            value_lines = value.split('\n')
            value_preview = value_lines[:50]
            preview = '\n'.join(value_preview)
            if len(value_lines) > 50:
                remaining = len(value_lines) - 50
                preview += f"\n... ({remaining} more lines)"
            console.print(Panel(
                preview,
                title=key,
                border_style="green"
            ))
    
    def _show_compressed_evidence(self, compressed: Dict):
        """Display compressed evidence in verbose mode"""
        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table
        
        console = Console()
        
        console.print("\n[bold cyan]📦 Compressed Evidence:[/bold cyan]")
        
        # Show patterns
        patterns = compressed.get("patterns", [])
        if patterns:
            console.print(f"\n[bold]Patterns ({len(patterns)} total):[/bold]")
            table = Table(title="Top Patterns")
            table.add_column("Pattern", style="cyan")
            table.add_column("Count", style="yellow")
            table.add_column("Sample", style="dim")
            
            for p in patterns[:20]:
                sample = p.get("samples", [""])[0][:60] if p.get("samples") else ""
                table.add_row(
                    p.get("canonical", "")[:80],
                    str(p.get("count", 0)),
                    sample
                )
            console.print(table)
        
        # Show sample lines
        sample_lines = compressed.get("sample_lines", [])
        if sample_lines:
            console.print(f"\n[bold]Sample Lines ({len(sample_lines)} total):[/bold]")
            preview_lines = sample_lines[:30]
            preview = '\n'.join(preview_lines)
            if len(sample_lines) > 30:
                remaining = len(sample_lines) - 30
                preview += f"\n... ({remaining} more lines)"
            console.print(Panel(
                preview,
                title="Representative Log Lines",
                border_style="magenta"
            ))
        
        # Show status snapshots summary
        status_snapshots = compressed.get("status_snapshots", {})
        if status_snapshots:
            console.print(f"\n[bold]Status Snapshots ({len(status_snapshots)} keys):[/bold]")
            for key, value in list(status_snapshots.items())[:5]:
                value_lines = value.split('\n')
                preview = value_lines[:20]
                preview_text = '\n'.join(preview)
                if len(value_lines) > 20:
                    remaining = len(value_lines) - 20
                    preview_text += f"\n... ({remaining} more lines)"
                console.print(Panel(
                    preview_text,
                    title=key,
                    border_style="yellow"
                ))
    
    def _show_llm_prompt(self, prompt: str):
        """Display LLM prompt in verbose mode"""
        from rich.console import Console
        from rich.panel import Panel
        from rich.syntax import Syntax
        
        console = Console()
        
        console.print("\n[bold cyan]🤖 LLM Prompt:[/bold cyan]")
        
        # Show prompt with syntax highlighting
        console.print(Panel(
            prompt,
            title="Prompt Sent to LLM",
            border_style="red"
        ))
        
        # Show token estimate
        estimated_tokens = len(prompt.split()) * 1.3  # Rough estimate
        console.print(f"[dim]Estimated prompt tokens: ~{int(estimated_tokens)}[/dim]")
    
    def _save_debug_info(self, incident, logs: str, status: Dict, compressed: Dict, prompt: Optional[str] = None):
        """Save debug information to file"""
        import json
        from pathlib import Path
        
        debug_dir = Config.BASE_DIR / "debug"
        debug_dir.mkdir(exist_ok=True)
        
        debug_file = debug_dir / f"{incident.id}-debug.json"
        
        debug_data = {
            "incident_id": incident.id,
            "component": incident.component.value,
            "symptom": incident.symptom,
            "timestamp": datetime.now().isoformat(),
            "raw_logs": logs,
            "status_snapshots": status,
            "compressed_evidence": {
                "patterns": compressed.get("patterns", []),
                "sample_lines": compressed.get("sample_lines", []),
                "status_snapshots": compressed.get("status_snapshots", {}),
                "total_lines": compressed.get("total_lines", 0),
                "unique_patterns": compressed.get("unique_patterns", 0)
            },
            "llm_prompt": prompt
        }
        
        with open(debug_file, 'w') as f:
            json.dump(debug_data, f, indent=2, default=str)
        
        print(f"\n💾 Debug info saved to: {debug_file}")
    
    def continue_diagnosis(
        self, incident: Incident, collect_fresh: bool = True
    ) -> Incident:
        """Continue diagnosis with fresh evidence"""
        if collect_fresh:
            print("🔍 Collecting fresh evidence...")
            # Collect shorter window for follow-up
            self.collector.time_window_minutes = 10
            logs, status = self.collector.collect_for_component(
                incident.component
            )
            
            compressed = self.compressor.compress(logs, status)
            
            evidence_snapshot = EvidenceSnapshot(
                timestamp=datetime.now(),
                filters={
                    "component": incident.component.value,
                    "time_window_minutes": 10
                },
                patterns=compressed.get("patterns", []),
                snippet_tail="\n".join(compressed.get("sample_lines", [])[-10:]),
                status_snapshots=compressed.get("status_snapshots", {})
            )
            incident = self.store.add_evidence(incident, evidence_snapshot)
        
        # Get follow-up diagnosis
        print("🤖 Re-analyzing with LLM...")
        compressed = {
            "patterns": [],
            "sample_lines": [],
            "status_snapshots": {}
        }
        
        # Get latest evidence
        for entry in reversed(incident.history):
            if entry.type == "evidence":
                compressed["patterns"] = entry.data.get("patterns", [])
                compressed["sample_lines"] = entry.data.get("snippet_tail", "").split('\n')
                compressed["status_snapshots"] = entry.data.get("status_snapshots", {})
                break
        
        diagnosis = self.llm.diagnose(incident, compressed)
        incident = self.store.add_diagnosis(incident, diagnosis)
        
        return incident
    
    def execute_action(
        self, incident: Incident, command_index: int
    ) -> Optional[ActionExecution]:
        """Execute a command from the latest diagnosis"""
        # Get latest diagnosis
        latest_diagnosis = None
        for entry in reversed(incident.history):
            if entry.type == "diagnosis":
                latest_diagnosis = Diagnosis(**entry.data)
                break
        
        if not latest_diagnosis:
            print("❌ No diagnosis found")
            return None
        
        if command_index < 0 or command_index >= len(latest_diagnosis.commands):
            print(f"❌ Invalid command index: {command_index}")
            return None
        
        command = latest_diagnosis.commands[command_index]
        
        # Execute with confirmation
        execution = self.executor.execute_with_confirmation(command)
        
        if execution:
            # Get user feedback
            print("\nDid this help? (better/same/worse): ", end="")
            feedback = input().strip()
            execution.user_feedback = feedback
            
            incident = self.store.add_action_execution(incident, execution)
            
            # Continue diagnosis if user wants
            if feedback.lower() in ["better", "same"]:
                print("\n🔄 Collecting fresh evidence and re-analyzing...")
                incident = self.continue_diagnosis(incident, collect_fresh=True)
        
        return execution

