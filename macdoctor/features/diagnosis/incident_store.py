"""Incident storage and session management"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from macdoctor.core.config import Config
from macdoctor.core.models import (
    Component, Incident, IncidentStatus, HistoryEntry, EvidenceSnapshot,
    Diagnosis, ActionExecution
)


class IncidentStore:
    """Manages incident storage and retrieval"""
    
    def __init__(self):
        Config.ensure_directories()
        self.incidents_dir = Config.INCIDENTS_DIR
    
    def create_incident(
        self, component: Component, symptom: Optional[str] = None
    ) -> Incident:
        """Create a new incident"""
        now = datetime.now()
        incident_id = f"incident-{now.strftime('%Y%m%d-%H%M%S')}-{component.value}"
        
        incident = Incident(
            id=incident_id,
            created_at=now,
            component=component,
            symptom=symptom,
            status=IncidentStatus.ONGOING,
            history=[],
            last_update=now
        )
        
        self._save(incident)
        return incident
    
    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """Get incident by ID"""
        path = self.incidents_dir / f"{incident_id}.json"
        if not path.exists():
            return None
        
        with open(path, 'r') as f:
            data = json.load(f)
        
        return Incident(**data)
    
    def list_incidents(self) -> List[Incident]:
        """List all incidents"""
        incidents = []
        for path in self.incidents_dir.glob("incident-*.json"):
            try:
                with open(path, 'r') as f:
                    data = json.load(f)
                incidents.append(Incident(**data))
            except Exception:
                continue
        
        # Sort by last_update descending
        incidents.sort(key=lambda x: x.last_update, reverse=True)
        return incidents
    
    def add_evidence(
        self, incident: Incident, evidence: EvidenceSnapshot
    ) -> Incident:
        """Add evidence snapshot to incident"""
        entry = HistoryEntry(
            type="evidence",
            timestamp=evidence.timestamp,
            data={
                "filters": evidence.filters,
                "patterns": evidence.patterns,
                "snippet_tail": evidence.snippet_tail,
                "status_snapshots": evidence.status_snapshots
            }
        )
        incident.history.append(entry)
        incident.last_update = datetime.now()
        self._save(incident)
        return incident
    
    def add_diagnosis(
        self, incident: Incident, diagnosis: Diagnosis
    ) -> Incident:
        """Add diagnosis to incident"""
        entry = HistoryEntry(
            type="diagnosis",
            timestamp=datetime.now(),
            data=diagnosis.model_dump()
        )
        incident.history.append(entry)
        incident.last_update = datetime.now()
        self._save(incident)
        return incident
    
    def add_action_execution(
        self, incident: Incident, execution: ActionExecution
    ) -> Incident:
        """Add action execution to incident"""
        entry = HistoryEntry(
            type="action_execution",
            timestamp=execution.timestamp,
            data=execution.model_dump()
        )
        incident.history.append(entry)
        incident.last_update = datetime.now()
        self._save(incident)
        return incident
    
    def update_status(
        self, incident: Incident, status: IncidentStatus
    ) -> Incident:
        """Update incident status"""
        incident.status = status
        incident.last_update = datetime.now()
        self._save(incident)
        return incident
    
    def _save(self, incident: Incident):
        """Save incident to disk"""
        path = self.incidents_dir / f"{incident.id}.json"
        with open(path, 'w') as f:
            json.dump(incident.model_dump(mode='json'), f, indent=2, default=str)

