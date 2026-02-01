"""Safety and policy layer for MacDoctor"""

import re
from typing import Any, Dict, List, Optional, Tuple
from macdoctor.core.config import Config
from macdoctor.core.models import RiskLevel


class SafetyLayer:
    """Validates commands against safety policies"""
    
    # Blocklist patterns
    BLOCKLIST_PATTERNS = [
        r'rm\s+-rf\s+/',
        r'diskutil\s+erase',
        r'nvram\s+-c',
        r'dd\s+if=.*\s+of=/dev/',
        r'mkfs\s+',
        r'format\s+',
    ]
    
    # Blocklist paths
    BLOCKLIST_PATHS = [
        '/System/',
        '/Library/Extensions/',
        '/usr/lib/',
        '/bin/',
        '/sbin/',
    ]
    
    # Allowlist patterns (safe commands)
    ALLOWLIST_PATTERNS = [
        r'pkill\s+\w+',
        r'killall\s+',
        r'networksetup\s+',
        r'dscacheutil\s+',
        r'rm\s+~/Library/Preferences/.*\.plist',
        r'sudo\s+pkill\s+\w+',
        r'sudo\s+killall\s+',
    ]
    
    def __init__(self):
        pass
    
    def validate_command(
        self, command: Dict[str, Any]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate a command against safety policies.
        Returns (is_allowed, reason_if_blocked)
        """
        cmd_str = command.get("command", "")
        danger_level = command.get("danger_level", "medium").lower()
        
        # Check blocklist
        for pattern in self.BLOCKLIST_PATTERNS:
            if re.search(pattern, cmd_str, re.IGNORECASE):
                return False, f"Command matches blocklist pattern: {pattern}"
        
        # Check blocklist paths
        for path in self.BLOCKLIST_PATHS:
            if path in cmd_str:
                return False, f"Command attempts to modify protected path: {path}"
        
        # Check risk level policy
        if danger_level == RiskLevel.HIGH.value:
            if not Config.ALLOW_HIGH_RISK:
                return False, "High-risk commands are blocked in v1"
        
        if danger_level == RiskLevel.MEDIUM.value:
            if not Config.ALLOW_MEDIUM_RISK:
                return False, "Medium-risk commands are blocked"
        
        if danger_level == RiskLevel.LOW.value:
            if not Config.ALLOW_LOW_RISK:
                return False, "Low-risk commands are blocked"
        
        # Additional validation: check for sudo in dangerous contexts
        if "sudo" in cmd_str:
            # Extra scrutiny for sudo commands
            if any(pattern in cmd_str for pattern in ["rm -rf", "format", "erase"]):
                return False, "Sudo commands with destructive operations are blocked"
        
        return True, None
    
    def requires_extra_confirmation(self, command: Dict[str, any]) -> bool:
        """Check if command requires extra confirmation"""
        danger_level = command.get("danger_level", "medium").lower()
        return danger_level in [RiskLevel.MEDIUM.value, RiskLevel.HIGH.value]
    
    def get_confirmation_prompt(self, command: Dict[str, any]) -> str:
        """Get confirmation prompt for command"""
        danger_level = command.get("danger_level", "medium").lower()
        label = command.get("label", "Unknown action")
        cmd_str = command.get("command", "")
        
        risk_display = danger_level.upper()
        
        prompt = f"""
Suggested action:
[{risk_display} RISK] {label}

Command:
{cmd_str}

Run this command?
1) Yes
2) No
3) Quit incident

Choose: """
        
        if danger_level == RiskLevel.MEDIUM.value:
            prompt += "\n⚠️  MEDIUM RISK: Type 'RUN' to confirm: "
        
        return prompt

