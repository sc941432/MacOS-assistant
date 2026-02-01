"""Privacy orchestrator for MacDoctor"""

from datetime import datetime
from typing import Dict, Optional
from macdoctor.features.privacy.collector import PrivacyCollector
from macdoctor.features.privacy.llm_service import PrivacyLLMService
from macdoctor.features.privacy.executor import PrivacyExecutor
from macdoctor.features.privacy.safety import PrivacySafetyLayer
from macdoctor.features.diagnosis.incident_store import IncidentStore
from macdoctor.core.models import (
    Component, Incident, EvidenceSnapshot, ActionExecution
)


class PrivacyOrchestrator:
    """Orchestrator for privacy workflow"""
    
    def __init__(self, backend: Optional[str] = None, backend_config: Optional[Dict] = None):
        self.collector = PrivacyCollector()
        self.llm = PrivacyLLMService(backend=backend, backend_config=backend_config)
        self.executor = PrivacyExecutor()
        self.safety = PrivacySafetyLayer()
        self.store = IncidentStore()
    
    def start_audit(self, verbose: bool = False) -> Incident:
        """Start a privacy audit"""
        # Create incident
        incident = self.store.create_incident(Component.PRIVACY, "User requested a full privacy audit.")
        
        # Collect evidence
        print("🔍 Collecting privacy data...")
        privacy_data = self.collector.collect_all()
        
        if verbose:
            self._show_collected_data(privacy_data)
        
        # Store evidence snapshot
        evidence_snapshot = EvidenceSnapshot(
            timestamp=datetime.now(),
            filters={"component": "privacy", "type": "audit"},
            patterns=[],
            snippet_tail="",
            status_snapshots={
                "apps_permissions": str(len(privacy_data["apps_permissions"])),
                "background_items": str(len(privacy_data["background_items"])),
                "settings": str(privacy_data["settings"])
            }
        )
        incident = self.store.add_evidence(incident, evidence_snapshot)
        
        # Get LLM analysis
        print("🤖 Analyzing with LLM...")
        
        if verbose:
            self._show_llm_input_data(privacy_data)
        
        result = self.llm.audit(
            privacy_data["apps_permissions"],
            privacy_data["background_items"],
            privacy_data["settings"],
            return_prompt=verbose
        )
        
        if verbose:
            audit_result, prompt = result
            self._show_llm_prompt(prompt)
            self._show_llm_response(audit_result.model_dump())
        else:
            audit_result = result
        
        # Store diagnosis
        from macdoctor.core.models import HistoryEntry
        entry = HistoryEntry(
            type="diagnosis",
            timestamp=datetime.now(),
            data=audit_result.model_dump()
        )
        incident.history.append(entry)
        incident.last_update = datetime.now()
        self.store._save(incident)
        
        return incident
    
    def analyze_app(self, app_name_or_bundle_id: str, verbose: bool = False) -> Incident:
        """Analyze a single app"""
        # Create incident
        incident = self.store.create_incident(
            Component.PRIVACY,
            f"User requested privacy analysis for: {app_name_or_bundle_id}"
        )
        
        # Collect app data
        print(f"🔍 Collecting data for {app_name_or_bundle_id}...")
        app_data = self.collector.collect_app_permissions_for_app(app_name_or_bundle_id)
        
        if not app_data:
            print(f"❌ App not found: {app_name_or_bundle_id}")
            return incident
        
        # Get background items for this app
        all_background = self.collector.collect_background_items()
        app_background = [
            item for item in all_background
            if (item.get("owner_bundle_id") == app_data.get("bundle_id") or
                item.get("owner_app_name") == app_data.get("app_name"))
        ]
        
        if verbose:
            print(f"\nApp: {app_data.get('app_name')}")
            print(f"Bundle ID: {app_data.get('bundle_id')}")
            print(f"Permissions: {app_data.get('permissions', {})}")
            print(f"Background items: {len(app_background)}")
        
        # Store evidence
        evidence_snapshot = EvidenceSnapshot(
            timestamp=datetime.now(),
            filters={"component": "privacy", "type": "app_analysis", "app": app_name_or_bundle_id},
            patterns=[],
            snippet_tail="",
            status_snapshots={"app_data": str(app_data), "background_items": str(app_background)}
        )
        incident = self.store.add_evidence(incident, evidence_snapshot)
        
        # Get LLM analysis
        print("🤖 Analyzing with LLM...")
        
        if verbose:
            self._show_llm_input_data({"app_data": app_data, "background_items": app_background})
        
        result = self.llm.analyze_app(app_data, app_background, return_prompt=verbose)
        
        if verbose:
            analysis, prompt = result
            self._show_llm_prompt(prompt)
            self._show_llm_response(analysis.model_dump())
        else:
            analysis = result
        
        # Store diagnosis
        from macdoctor.core.models import HistoryEntry
        entry = HistoryEntry(
            type="diagnosis",
            timestamp=datetime.now(),
            data=analysis.model_dump()
        )
        incident.history.append(entry)
        incident.last_update = datetime.now()
        self.store._save(incident)
        
        return incident
    
    def analyze_background(self, verbose: bool = False) -> Incident:
        """Analyze background items"""
        # Create incident
        incident = self.store.create_incident(Component.PRIVACY, "User requested background items analysis.")
        
        # Collect background items
        print("🔍 Collecting background items...")
        background_items = self.collector.collect_background_items()
        
        if verbose:
            print(f"\nFound {len(background_items)} background items")
            for item in background_items:
                print(f"  - {item.get('label')} ({item.get('type')})")
        
        # Store evidence
        evidence_snapshot = EvidenceSnapshot(
            timestamp=datetime.now(),
            filters={"component": "privacy", "type": "background_analysis"},
            patterns=[],
            snippet_tail="",
            status_snapshots={"background_items": str(background_items)}
        )
        incident = self.store.add_evidence(incident, evidence_snapshot)
        
        # Get LLM analysis
        print("🤖 Analyzing with LLM...")
        
        if verbose:
            self._show_llm_input_data({"background_items": background_items})
        
        result = self.llm.analyze_background(background_items, return_prompt=verbose)
        
        if verbose:
            analysis, prompt = result
            self._show_llm_prompt(prompt)
            self._show_llm_response(analysis)
        else:
            analysis = result
        
        # Store diagnosis
        from macdoctor.core.models import HistoryEntry
        entry = HistoryEntry(
            type="diagnosis",
            timestamp=datetime.now(),
            data=analysis
        )
        incident.history.append(entry)
        incident.last_update = datetime.now()
        self.store._save(incident)
        
        return incident
    
    def harden(self, verbose: bool = False) -> Incident:
        """Generate hardening recommendations"""
        # Create incident
        incident = self.store.create_incident(Component.PRIVACY, "User requested privacy hardening recommendations.")
        
        # Collect settings
        print("🔍 Collecting system settings...")
        settings = self.collector.collect_privacy_settings()
        
        if verbose:
            print(f"\nCurrent settings:")
            for key, value in settings.items():
                print(f"  {key}: {value}")
        
        # Store evidence
        evidence_snapshot = EvidenceSnapshot(
            timestamp=datetime.now(),
            filters={"component": "privacy", "type": "harden"},
            patterns=[],
            snippet_tail="",
            status_snapshots={"settings": str(settings)}
        )
        incident = self.store.add_evidence(incident, evidence_snapshot)
        
        # Get LLM recommendations
        print("🤖 Generating recommendations...")
        
        if verbose:
            self._show_llm_input_data({"settings": settings})
        
        result = self.llm.harden(settings, return_prompt=verbose)
        
        if verbose:
            hardening, prompt = result
            self._show_llm_prompt(prompt)
            self._show_llm_response(hardening.model_dump())
        else:
            hardening = result
        
        # Store diagnosis
        from macdoctor.core.models import HistoryEntry
        entry = HistoryEntry(
            type="diagnosis",
            timestamp=datetime.now(),
            data=hardening.model_dump()
        )
        incident.history.append(entry)
        incident.last_update = datetime.now()
        self.store._save(incident)
        
        return incident
    
    def execute_action(
        self, incident: Incident, action_index: int
    ) -> Optional[ActionExecution]:
        """Execute a privacy action"""
        # Get latest diagnosis
        latest_diagnosis = None
        for entry in reversed(incident.history):
            if entry.type == "diagnosis":
                latest_diagnosis = entry.data
                break
        
        if not latest_diagnosis:
            print("❌ No diagnosis found")
            return None
        
        # Extract actions from diagnosis
        actions = []
        if "risk_items" in latest_diagnosis:
            for risk_item in latest_diagnosis["risk_items"]:
                actions.extend(risk_item.get("suggested_actions", []))
        elif "recommendations" in latest_diagnosis:
            for rec in latest_diagnosis["recommendations"]:
                # Convert recommendation to action format
                action = {
                    "id": rec.get("id"),
                    "label": f"Change {rec.get('setting')}",
                    "action_type": rec.get("action_type"),
                    "target": {
                        "setting": rec.get("setting"),
                        "value": rec.get("recommended_value")
                    },
                    "danger_level": rec.get("danger_level", "low"),
                    "expected_effect": rec.get("expected_effect")
                }
                actions.append(action)
        elif "items" in latest_diagnosis:
            # Background items analysis format
            for item in latest_diagnosis["items"]:
                actions.extend(item.get("suggested_actions", []))
        
        if action_index < 0 or action_index >= len(actions):
            print(f"❌ Invalid action index: {action_index}")
            return None
        
        action = actions[action_index]
        
        # Safety check
        is_allowed, reason = self.safety.validate_action(action)
        if not is_allowed:
            print(f"❌ Action blocked: {reason}")
            return None
        
        # Get confirmation
        if self.safety.requires_extra_confirmation(action):
            prompt = self.safety.get_confirmation_prompt(action)
            print(prompt)
            
            if action.get("danger_level", "medium").lower() == "medium":
                response = input().strip()
                if response.upper() != "RESET":
                    print("Action cancelled.")
                    return None
            else:
                response = input().strip()
                if response not in ["1", "Yes", "yes", "y", "Y"]:
                    print("Action cancelled.")
                    return None
        else:
            prompt = self.safety.get_confirmation_prompt(action)
            print(prompt)
            response = input().strip()
            if response not in ["1", "Yes", "yes", "y", "Y"]:
                print("Action cancelled.")
                return None
        
        # Execute
        execution = self.executor.execute_action(action)
        
        if execution:
            # Get user feedback
            print("\nDid this help? (better/same/worse): ", end="")
            feedback = input().strip()
            execution.user_feedback = feedback
            
            incident = self.store.add_action_execution(incident, execution)
        
        return execution
    
    def _show_collected_data(self, privacy_data: Dict):
        """Show collected data in verbose mode"""
        from rich.console import Console
        from rich.panel import Panel
        
        console = Console()
        
        console.print("\n[bold cyan]📋 Collected Privacy Data:[/bold cyan]")
        
        apps = privacy_data.get("apps_permissions", [])
        if apps:
            console.print(f"\n[bold]Apps with permissions:[/bold] {len(apps)}")
            for app in apps[:10]:
                console.print(f"  - {app.get('app_name', 'Unknown')} ({app.get('bundle_id', 'N/A')})")
        
        background = privacy_data.get("background_items", [])
        if background:
            console.print(f"\n[bold]Background items:[/bold] {len(background)}")
            for item in background[:10]:
                console.print(f"  - {item.get('label', 'Unknown')} ({item.get('type', 'N/A')})")
        
        settings = privacy_data.get("settings", {})
        if settings:
            console.print(f"\n[bold]System settings:[/bold]")
            for key, value in settings.items():
                console.print(f"  {key}: {value}")
    
    def _show_llm_input_data(self, data: Dict):
        """Show the data being sent to LLM"""
        import json
        from rich.console import Console
        from rich.panel import Panel
        from rich.syntax import Syntax
        
        console = Console()
        
        console.print("\n[bold cyan]📤 Data Being Sent to LLM:[/bold cyan]")
        
        # Format as JSON
        json_str = json.dumps(data, indent=2, default=str)
        
        # Show in a panel with syntax highlighting
        console.print(Panel(
            Syntax(json_str, "json", theme="monokai", line_numbers=True),
            title="LLM Input Data (JSON)",
            border_style="green"
        ))
        
        # Show size estimate
        estimated_tokens = len(json_str.split()) * 1.3
        console.print(f"[dim]Estimated input tokens: ~{int(estimated_tokens)}[/dim]")
    
    def _show_llm_prompt(self, prompt: str):
        """Show the LLM prompt"""
        from rich.console import Console
        from rich.panel import Panel
        from rich.syntax import Syntax
        
        console = Console()
        
        console.print("\n[bold cyan]🤖 LLM Prompt:[/bold cyan]")
        
        # Show prompt in a panel
        console.print(Panel(
            prompt,
            title="Full Prompt Sent to LLM",
            border_style="yellow"
        ))
        
        # Show token estimate
        estimated_tokens = len(prompt.split()) * 1.3
        console.print(f"[dim]Estimated prompt tokens: ~{int(estimated_tokens)}[/dim]")
    
    def _show_llm_response(self, response: Dict):
        """Show the LLM response"""
        import json
        from rich.console import Console
        from rich.panel import Panel
        from rich.syntax import Syntax
        
        console = Console()
        
        console.print("\n[bold cyan]📥 LLM Response:[/bold cyan]")
        
        # Format as JSON
        json_str = json.dumps(response, indent=2, default=str)
        
        # Show in a panel with syntax highlighting
        console.print(Panel(
            Syntax(json_str, "json", theme="monokai", line_numbers=True),
            title="LLM Response (JSON)",
            border_style="blue"
        ))

