"""Data models for MacDoctor"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Component(str, Enum):
    """Supported diagnostic components"""
    BLUETOOTH = "bluetooth"
    WIFI = "wifi"
    NETWORK = "network"
    PROCESS = "process"
    SYSTEM = "system"
    PRIVACY = "privacy"


class IncidentStatus(str, Enum):
    """Incident status"""
    ONGOING = "ongoing"
    RESOLVED = "resolved"
    ABANDONED = "abandoned"


class RiskLevel(str, Enum):
    """Command risk levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EvidenceSnapshot(BaseModel):
    """Evidence collection snapshot"""
    timestamp: datetime
    filters: Dict[str, Any]
    patterns: List[Dict[str, Any]]
    snippet_tail: str
    status_snapshots: Dict[str, str]


class Diagnosis(BaseModel):
    """LLM diagnosis output"""
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    probable_causes: List[str]
    commands: List[Dict[str, Any]]
    manual_steps: List[str]
    rollback_notes: Optional[str] = None


class ActionExecution(BaseModel):
    """Action execution record"""
    timestamp: datetime
    action: Dict[str, Any]
    exit_code: int
    stdout_tail: str
    stderr_tail: str
    user_feedback: Optional[str] = None


class HistoryEntry(BaseModel):
    """Incident history entry"""
    type: str  # "evidence", "diagnosis", "action_execution"
    timestamp: datetime
    data: Dict[str, Any]


class Incident(BaseModel):
    """Incident model"""
    id: str
    created_at: datetime
    component: Component
    symptom: Optional[str] = None
    status: IncidentStatus = IncidentStatus.ONGOING
    history: List[HistoryEntry] = Field(default_factory=list)
    last_update: datetime


# Privacy-specific models

class PermissionStatus(str, Enum):
    """Permission status values"""
    ALLOWED = "allowed"
    DENIED = "denied"
    UNSET = "unset"


class AppPermission(BaseModel):
    """App permission information"""
    app_name: str
    bundle_id: str
    path: str
    permissions: Dict[str, Any]  # e.g., {"camera": "allowed", "microphone": "denied", ...}


class BackgroundItem(BaseModel):
    """Background/login item information"""
    label: str
    type: str  # "login_item", "launch_agent", "launch_daemon", "background_item"
    owner_app_name: Optional[str] = None
    owner_bundle_id: Optional[str] = None
    plist_path: Optional[str] = None
    enabled: bool = True
    run_at_load: bool = True


class PrivacySettings(BaseModel):
    """Privacy-related system settings"""
    firewall_enabled: Optional[bool] = None
    stealth_mode: Optional[bool] = None
    filevault_enabled: Optional[bool] = None
    location_services_enabled: Optional[bool] = None
    auto_join_wifi_enabled: Optional[bool] = None
    analytics_sharing_enabled: Optional[bool] = None
    personalized_ads_enabled: Optional[bool] = None


class PrivacyRiskItem(BaseModel):
    """Privacy risk item from LLM"""
    id: str
    kind: str  # "app", "setting", "background_item"
    label: str
    why_risky: str
    severity: str  # "low", "medium", "high"
    suggested_actions: List[Dict[str, Any]]


class PrivacyAudit(BaseModel):
    """Privacy audit output from LLM"""
    summary: str
    risk_items: List[PrivacyRiskItem]


class PrivacyAppAnalysis(BaseModel):
    """Single app privacy analysis"""
    summary: str
    app_name: str
    bundle_id: str
    permissions_explanation: str
    risk_items: List[PrivacyRiskItem]


class PrivacyHardeningRecommendation(BaseModel):
    """Hardening recommendation"""
    id: str
    setting: str
    current_value: str
    recommended_value: str
    why: str
    danger_level: str  # "low", "medium"
    action_type: str  # "toggle_setting", "open_settings_pane", "manual_instruction"
    expected_effect: str


class PrivacyHardening(BaseModel):
    """Privacy hardening output from LLM"""
    summary: str
    recommendations: List[PrivacyHardeningRecommendation]

