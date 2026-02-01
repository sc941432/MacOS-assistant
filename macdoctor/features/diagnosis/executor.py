"""Command executor with human-in-the-loop"""

import subprocess
import sys
from datetime import datetime
from typing import Any, Dict, Optional, Tuple
from macdoctor.core.models import ActionExecution
from macdoctor.features.diagnosis.safety import SafetyLayer


class Executor:
    """Executes commands with safety validation and user confirmation"""
    
    def __init__(self):
        self.safety = SafetyLayer()
    
    def execute_with_confirmation(
        self, command: Dict[str, Any], auto_confirm: bool = False
    ) -> Optional[ActionExecution]:
        """
        Execute command after safety check and user confirmation.
        Returns ActionExecution if executed, None if cancelled.
        """
        # Safety check
        is_allowed, reason = self.safety.validate_command(command)
        if not is_allowed:
            print(f"❌ Command blocked: {reason}")
            return None
        
        # Get confirmation
        if not auto_confirm:
            prompt = self.safety.get_confirmation_prompt(command)
            print(prompt)
            
            # Handle medium/high risk extra confirmation
            if self.safety.requires_extra_confirmation(command):
                response = input().strip()
                if response.upper() != "RUN":
                    print("Command cancelled.")
                    return None
            else:
                response = input().strip()
                if response not in ["1", "Yes", "yes", "y", "Y"]:
                    print("Command cancelled.")
                    return None
        
        # Execute
        return self._execute(command)
    
    def _execute(self, command: Dict[str, Any]) -> ActionExecution:
        """Execute the command"""
        cmd_str = command.get("command", "")
        needs_sudo = command.get("needs_sudo", False)
        
        # Prepare command
        if needs_sudo and not cmd_str.startswith("sudo"):
            cmd_str = f"sudo {cmd_str}"
        
        # Split command for subprocess
        # Handle shell commands with pipes/semicolons
        if ";" in cmd_str or "|" in cmd_str or "&&" in cmd_str:
            shell = True
            cmd = cmd_str
        else:
            shell = False
            cmd = cmd_str.split()
        
        print(f"🔄 Executing: {cmd_str}")
        
        try:
            result = subprocess.run(
                cmd,
                shell=shell,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            stdout_tail = self._tail(result.stdout, 20)
            stderr_tail = self._tail(result.stderr, 20)
            
            execution = ActionExecution(
                timestamp=datetime.now(),
                action=command,
                exit_code=result.returncode,
                stdout_tail=stdout_tail,
                stderr_tail=stderr_tail,
                user_feedback=None
            )
            
            if result.returncode == 0:
                print("✅ Command completed successfully")
            else:
                print(f"⚠️  Command exited with code {result.returncode}")
                if stderr_tail:
                    print(f"Error output: {stderr_tail}")
            
            return execution
            
        except subprocess.TimeoutExpired:
            print("❌ Command timed out")
            return ActionExecution(
                timestamp=datetime.now(),
                action=command,
                exit_code=-1,
                stdout_tail="",
                stderr_tail="Command timed out after 60 seconds",
                user_feedback=None
            )
        except Exception as e:
            print(f"❌ Error executing command: {e}")
            return ActionExecution(
                timestamp=datetime.now(),
                action=command,
                exit_code=-1,
                stdout_tail="",
                stderr_tail=str(e),
                user_feedback=None
            )
    
    def _tail(self, text: str, lines: int) -> str:
        """Get last N lines of text"""
        text_lines = text.split('\n')
        return '\n'.join(text_lines[-lines:])

