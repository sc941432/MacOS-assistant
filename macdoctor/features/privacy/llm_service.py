"""Privacy LLM service with specialized prompts"""

from typing import Dict, Any, Optional, Union, Tuple
from macdoctor.features.privacy.llm_backend import LLMClient, OpenAIBackend, CliBackend
from macdoctor.core.models import PrivacyAudit, PrivacyAppAnalysis, PrivacyHardening


class PrivacyLLMService:
    """LLM service for privacy analysis"""
    
    def __init__(self, backend: Optional[str] = None, backend_config: Optional[Dict[str, Any]] = None):
        """
        Initialize privacy LLM service.
        
        Args:
            backend: "openai" or "local" (default: "openai")
            backend_config: Optional config dict (e.g., {"command": ["ollama", "run", "llama2"]} for local)
        """
        if backend == "local":
            if not backend_config or "command" not in backend_config:
                raise ValueError("backend_config must include 'command' for local backend")
            self.client: LLMClient = CliBackend(backend_config["command"])
        else:
            self.client = OpenAIBackend()
    
    def audit(self, apps_permissions: list, background_items: list, settings: dict, return_prompt: bool = False) -> Union[PrivacyAudit, Tuple[PrivacyAudit, str]]:
        """Run privacy audit"""
        prompt = self._build_audit_prompt(apps_permissions, background_items, settings)
        
        response = self.client.complete(role="privacy_audit", prompt=prompt)
        
        result = PrivacyAudit(**response)
        if return_prompt:
            return result, prompt
        return result
    
    def analyze_app(self, app_data: dict, background_items: list, return_prompt: bool = False) -> Union[PrivacyAppAnalysis, Tuple[PrivacyAppAnalysis, str]]:
        """Analyze a single app"""
        prompt = self._build_app_prompt(app_data, background_items)
        
        response = self.client.complete(role="privacy_app", prompt=prompt)
        
        result = PrivacyAppAnalysis(**response)
        if return_prompt:
            return result, prompt
        return result
    
    def analyze_background(self, background_items: list, return_prompt: bool = False) -> Union[Dict[str, Any], Tuple[Dict[str, Any], str]]:
        """Analyze background items"""
        prompt = self._build_background_prompt(background_items)
        
        response = self.client.complete(role="privacy_background", prompt=prompt)
        
        if return_prompt:
            return response, prompt
        return response
    
    def harden(self, settings: dict, return_prompt: bool = False) -> Union[PrivacyHardening, Tuple[PrivacyHardening, str]]:
        """Generate hardening recommendations"""
        prompt = self._build_harden_prompt(settings)
        
        response = self.client.complete(role="privacy_harden", prompt=prompt)
        
        result = PrivacyHardening(**response)
        if return_prompt:
            return result, prompt
        return result
    
    def _build_audit_prompt(self, apps_permissions: list, background_items: list, settings: dict) -> str:
        """Build privacy audit prompt"""
        import json
        
        apps_json = json.dumps(apps_permissions, indent=2, default=str)
        background_json = json.dumps(background_items, indent=2, default=str)
        settings_json = json.dumps(settings, indent=2, default=str)
        
        # Check if permissions data is incomplete
        apps_with_permissions = [app for app in apps_permissions if app.get("permissions")]
        apps_without_permissions = [app for app in apps_permissions if not app.get("permissions")]
        
        permissions_warning = ""
        if len(apps_with_permissions) == 0 and len(apps_without_permissions) > 0:
            # NO permissions were read at all
            permissions_warning = f"""

⚠️ CRITICAL DATA LIMITATION - PERMISSIONS NOT AVAILABLE:
- Total apps found: {len(apps_permissions)}
- Apps with permission data: 0
- ALL apps show empty permissions ({{}}) because the TCC database could not be read.

REASON: The TCC (Transparency, Consent, and Control) database is protected by macOS and requires 
"Full Disk Access" permission to read. This is a security feature.

WHAT YOU CAN STILL ANALYZE:
1. Background/login items - these are available and can be analyzed
2. System privacy settings - firewall, FileVault, analytics sharing, etc.
3. App presence - you can identify which apps are installed
4. Known risky apps - you can flag apps that are commonly associated with privacy concerns
   (e.g., VPN apps, screen sharing apps, communication apps)

WHAT YOU CANNOT ANALYZE:
- Actual permission grants (camera, microphone, location, etc.) for individual apps
- Which apps have Full Disk Access
- Specific file/folder access permissions

RECOMMENDATION FOR USER:
- Focus your analysis on background items and system settings
- Suggest enabling Full Disk Access for MacDoctor if they want detailed permission analysis
- For apps with empty permissions, provide general privacy guidance based on app type
"""
        elif len(apps_with_permissions) < len(apps_permissions):
            # SOME permissions were read, but not all
            permissions_warning = f"""

⚠️ PARTIAL DATA LIMITATION:
- Total apps found: {len(apps_permissions)}
- Apps with permission data: {len(apps_with_permissions)}
- Apps without permission data: {len(apps_without_permissions)}
- Some apps show empty permissions ({{}}) because the TCC database could not be fully read.
  This is normal on macOS - the TCC database requires Full Disk Access to read completely.
  
FOCUS YOUR ANALYSIS:
- Prioritize apps that DO have permission data listed
- For apps with empty permissions, provide general privacy guidance based on app type
- Still analyze background items and system settings which are fully available
"""
        
        return f"""You are a macOS privacy and security assistant.

User context:
- Goal: Understand which apps can access sensitive resources and what to do about risky permissions.
- Technical level: intermediate (comfortable with CLI, wants safe guidance).
{permissions_warning}

Data:

- Apps and permissions (JSON):
  Each app object has the structure:
  {{
    "app_name": "string",
    "bundle_id": "string", 
    "path": "string",
    "permissions": {{}}  // This object contains permission grants if available
  }}
  
  The "permissions" object can contain keys like:
  - "camera": "allowed" | "denied" | "unset"
  - "microphone": "allowed" | "denied" | "unset"
  - "screen_recording": "allowed" | "denied" | "unset"
  - "full_disk": "allowed" | "denied" | "unset"
  - "location": "allowed" | "denied" | "unset"
  - "contacts": "allowed" | "denied" | "unset"
  - "calendar": "allowed" | "denied" | "unset"
  - "photos": "allowed" | "denied" | "unset"
  
  If "permissions" is an empty object ({{}}), it means permission data could not be read.
  
{apps_json}

- Background / login items (JSON):
{background_json}

- System privacy-related settings (JSON):
{settings_json}

Task:
1) Provide a short human-readable summary of the overall privacy situation.
2) Identify the top 3–7 "risk groups" (apps or settings) that deserve attention.
3) For each risk group, explain why it's noteworthy in 1–3 sentences.
4) Propose concrete, safe actions, ordered from lowest to highest impact.
5) Return ONLY valid JSON with:

{{
  "summary": "string",
  "risk_items": [
    {{
      "id": "string-id",
      "kind": "app|setting|background_item",
      "label": "short human-friendly name",
      "why_risky": "short explanation",
      "severity": "low|medium|high",
      "suggested_actions": [
        {{
          "id": "action-id",
          "label": "short description",
          "action_type": "tcc_reset|revoke_permission|review_in_settings|disable_login_item|quarantine_launch_agent|no_change",
          "target": {{ }},
          "danger_level": "low|medium|high",
          "expected_effect": "short explanation"
        }}
      ]
    }}
  ]
}}
"""
    
    def _build_app_prompt(self, app_data: dict, background_items: list) -> str:
        """Build single app analysis prompt"""
        import json
        
        app_json = json.dumps(app_data, indent=2, default=str)
        background_json = json.dumps(background_items, indent=2, default=str)
        
        return f"""You are a macOS privacy and security assistant.

Analyzing a single application for privacy concerns.

App data:
{app_json}

Background items related to this app:
{background_json}

Task:
1) Explain the app's permissions and likely reasons for each.
2) Flag suspicious combinations (e.g., unused app with Full Disk + Screen Recording).
3) Suggest precise actions (same schema as risk_items with a single item).

Return ONLY valid JSON with:
{{
  "summary": "string",
  "app_name": "{app_data.get('app_name', 'Unknown')}",
  "bundle_id": "{app_data.get('bundle_id', 'Unknown')}",
  "permissions_explanation": "detailed explanation",
  "risk_items": [
    {{
      "id": "string-id",
      "kind": "app",
      "label": "short human-friendly name",
      "why_risky": "short explanation",
      "severity": "low|medium|high",
      "suggested_actions": [
        {{
          "id": "action-id",
          "label": "short description",
          "action_type": "tcc_reset|revoke_permission|review_in_settings|disable_login_item|quarantine_launch_agent|no_change",
          "target": {{ }},
          "danger_level": "low|medium|high",
          "expected_effect": "short explanation"
        }}
      ]
    }}
  ]
}}
"""
    
    def _build_background_prompt(self, background_items: list) -> str:
        """Build background items analysis prompt"""
        import json
        
        background_json = json.dumps(background_items, indent=2, default=str)
        
        return f"""You are a macOS privacy and security assistant.

Analyzing background and login items.

Background items:
{background_json}

Task:
1) Explain what each background item does and whether it's necessary.
2) Identify which items are optional and can be safely disabled.
3) Suggest actions to disable unnecessary items.

Return ONLY valid JSON with:
{{
  "summary": "string",
  "items": [
    {{
      "id": "item-id",
      "label": "item label",
      "explanation": "what this does",
      "necessary": true|false,
      "suggested_actions": [
        {{
          "id": "action-id",
          "label": "short description",
          "action_type": "disable_login_item|quarantine_launch_agent|no_change",
          "target": {{ }},
          "danger_level": "low|medium",
          "expected_effect": "short explanation"
        }}
      ]
    }}
  ]
}}
"""
    
    def _build_harden_prompt(self, settings: dict) -> str:
        """Build hardening recommendations prompt"""
        import json
        
        settings_json = json.dumps(settings, indent=2, default=str)
        
        return f"""You are a macOS privacy and security assistant.

Analyzing system privacy settings and recommending hardening steps.

Current settings:
{settings_json}

Task:
1) Compare current state vs privacy-friendly baseline.
2) Suggest changes, ordered by impact vs usability.
3) Explain why each change matters.

Return ONLY valid JSON with:
{{
  "summary": "string",
  "recommendations": [
    {{
      "id": "rec-1",
      "setting": "firewall",
      "current_value": "...",
      "recommended_value": "...",
      "why": "short explanation",
      "danger_level": "low|medium",
      "action_type": "toggle_setting|open_settings_pane|manual_instruction",
      "expected_effect": "short"
    }}
  ]
}}
"""

