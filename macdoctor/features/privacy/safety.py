"""Privacy-specific safety layer"""

from typing import Any, Dict, Optional, Tuple
from macdoctor.core.config import Config
from macdoctor.core.models import RiskLevel


class PrivacySafetyLayer:
    """Validates privacy actions against safety policies"""
    
    def __init__(self):
        pass
    
    def validate_action(
        self, action: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate a privacy action against safety policies.
        Returns (is_allowed, reason_if_blocked)
        """
        action_type = action.get("action_type", "")
        danger_level = action.get("danger_level", "medium").lower()
        target = action.get("target", {})
        
        # Check risk level policy
        if danger_level == RiskLevel.HIGH.value:
            if not Config.ALLOW_HIGH_RISK:
                return False, "High-risk actions are blocked in v1"
        
        if danger_level == RiskLevel.MEDIUM.value:
            if not Config.ALLOW_MEDIUM_RISK:
                return False, "Medium-risk actions are blocked"
        
        if danger_level == RiskLevel.LOW.value:
            if not Config.ALLOW_LOW_RISK:
                return False, "Low-risk actions are blocked"
        
        # Action-specific validation
        if action_type == "tcc_reset":
            # TCC reset is generally safe (user can re-grant)
            if danger_level == "high":
                return False, "High-risk TCC resets are blocked"
        
        elif action_type == "quarantine_launch_agent":
            # Only allow user-level LaunchAgents
            plist_path = target.get("plist_path", "")
            if "/System/" in plist_path or "/Library/LaunchDaemons/" in plist_path:
                return False, "Cannot quarantine system-level LaunchAgents/Daemons"
        
        elif action_type == "toggle_setting":
            # Only allow safe settings
            setting = target.get("setting", "")
            if setting not in ["firewall", "stealth_mode"]:
                return False, f"Setting '{setting}' cannot be toggled automatically"
        
        return True, None
    
    def requires_extra_confirmation(self, action: Dict[str, Any]) -> bool:
        """Check if action requires extra confirmation"""
        danger_level = action.get("danger_level", "medium").lower()
        action_type = action.get("action_type", "")
        
        # Medium and high risk actions require extra confirmation
        if danger_level in [RiskLevel.MEDIUM.value, RiskLevel.HIGH.value]:
            return True
        
        # TCC resets always require confirmation
        if action_type in ["tcc_reset", "revoke_permission"]:
            return True
        
        return False
    
    def get_confirmation_prompt(self, action: Dict[str, Any]) -> str:
        """Get confirmation prompt for privacy action"""
        danger_level = action.get("danger_level", "medium").lower()
        label = action.get("label", "Unknown action")
        action_type = action.get("action_type", "")
        target = action.get("target", {})
        
        risk_display = danger_level.upper()
        
        # Build action description
        action_desc = self._describe_action(action_type, target)
        
        prompt = f"""
[{risk_display} RISK] {label}

{action_desc}

Proceed?
1) Yes
2) No
3) Show more info

Choose: """
        
        if danger_level == RiskLevel.MEDIUM.value:
            prompt += "\n⚠️  MEDIUM RISK: Type 'RESET' to confirm: "
        
        return prompt
    
    def _describe_action(self, action_type: str, target: Dict[str, Any]) -> str:
        """Describe what the action will do"""
        if action_type == "tcc_reset":
            service = target.get("service") or target.get("permission", "permission")
            bundle_id = target.get("bundle_id", "app")
            return f"This will reset {service} permission for {bundle_id} and force it to re-ask next time.\n\nCommand to be run:\n  tccutil reset {service} {bundle_id}"
        
        elif action_type == "revoke_permission":
            service = target.get("service") or target.get("permission", "permission")
            bundle_id = target.get("bundle_id", "app")
            return f"This will revoke {service} permission for {bundle_id}.\n\nCommand to be run:\n  tccutil reset {service} {bundle_id}"
        
        elif action_type == "disable_login_item":
            item_name = target.get("name") or target.get("label", "item")
            return f"This will remove '{item_name}' from login items.\n\nThe app will no longer start automatically at login."
        
        elif action_type == "quarantine_launch_agent":
            plist_path = target.get("plist_path", "")
            return f"This will move the LaunchAgent plist to quarantine:\n  {plist_path}\n\nThe agent will be disabled and can be restored later."
        
        elif action_type == "open_settings_pane":
            pane = target.get("pane", "Privacy & Security")
            return f"This will open System Settings to the {pane} pane.\n\nYou can then manually review and adjust settings."
        
        elif action_type == "toggle_setting":
            setting = target.get("setting", "")
            value = target.get("value", "")
            return f"This will set {setting} to {value}.\n\nThis may affect system behavior."
        
        else:
            return "This action will make changes to your system."

