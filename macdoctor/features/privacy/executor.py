"""Privacy action executor"""

import subprocess
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from macdoctor.core.models import ActionExecution
from macdoctor.core.config import Config


class PrivacyExecutor:
    """Executes privacy-related actions"""
    
    def __init__(self):
        self.quarantine_dir = Config.BASE_DIR / "quarantine"
        self.quarantine_dir.mkdir(exist_ok=True)
    
    def execute_action(
        self, action: Dict[str, Any], auto_confirm: bool = False
    ) -> Optional[ActionExecution]:
        """
        Execute a privacy action.
        
        Args:
            action: Action dict with action_type, target, etc.
            auto_confirm: Skip confirmation (for testing)
        
        Returns:
            ActionExecution if executed, None if cancelled
        """
        action_type = action.get("action_type", "")
        
        if action_type == "tcc_reset":
            return self._execute_tcc_reset(action)
        elif action_type == "revoke_permission":
            return self._execute_revoke_permission(action)
        elif action_type == "disable_login_item":
            return self._execute_disable_login_item(action)
        elif action_type == "quarantine_launch_agent":
            return self._execute_quarantine_launch_agent(action)
        elif action_type == "open_settings_pane":
            return self._execute_open_settings_pane(action)
        elif action_type == "toggle_setting":
            return self._execute_toggle_setting(action)
        elif action_type == "no_change":
            return None
        else:
            print(f"⚠️  Unknown action type: {action_type}")
            return None
    
    def _execute_tcc_reset(self, action: Dict[str, Any]) -> ActionExecution:
        """Reset TCC permission using tccutil"""
        target = action.get("target", {})
        service = target.get("service") or target.get("permission")
        bundle_id = target.get("bundle_id")
        
        if not service or not bundle_id:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail="Missing service or bundle_id in target",
                user_feedback=None
            )
        
        # Map permission names to tccutil service names
        service_map = {
            "camera": "Camera",
            "microphone": "Microphone",
            "screen_recording": "ScreenRecording",
            "full_disk": "All",
            "location": "Location",
            "contacts": "AddressBook",
            "calendar": "Calendar",
            "reminders": "Reminders",
            "photos": "Photos"
        }
        
        tcc_service = service_map.get(service.lower(), service)
        
        cmd = ["tccutil", "reset", tcc_service, bundle_id]
        
        print(f"🔄 Resetting {service} permission for {bundle_id}...")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=result.returncode,
                stdout_tail=self._tail(result.stdout, 20),
                stderr_tail=self._tail(result.stderr, 20),
                user_feedback=None
            )
        except Exception as e:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail=str(e),
                user_feedback=None
            )
    
    def _execute_revoke_permission(self, action: Dict[str, Any]) -> ActionExecution:
        """Revoke permission (similar to tcc_reset)"""
        # For now, treat as tcc_reset
        return self._execute_tcc_reset(action)
    
    def _execute_disable_login_item(self, action: Dict[str, Any]) -> ActionExecution:
        """Disable a login item"""
        target = action.get("target", {})
        item_name = target.get("name") or target.get("label")
        
        if not item_name:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail="Missing item name in target",
                user_feedback=None
            )
        
        # Use osascript to remove login item
        script = f'''
        tell application "System Events"
            try
                delete login item "{item_name}"
            on error
                return "Error: Could not remove login item"
            end try
        end tell
        '''
        
        print(f"🔄 Removing login item: {item_name}...")
        
        try:
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=result.returncode,
                stdout_tail=self._tail(result.stdout, 20),
                stderr_tail=self._tail(result.stderr, 20),
                user_feedback=None
            )
        except Exception as e:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail=str(e),
                user_feedback=None
            )
    
    def _execute_quarantine_launch_agent(self, action: Dict[str, Any]) -> ActionExecution:
        """Quarantine a LaunchAgent by moving its plist"""
        target = action.get("target", {})
        plist_path = target.get("plist_path")
        
        if not plist_path:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail="Missing plist_path in target",
                user_feedback=None
            )
        
        source_path = Path(plist_path)
        
        if not source_path.exists():
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail=f"Plist not found: {plist_path}",
                user_feedback=None
            )
        
        # Move to quarantine directory
        dest_path = self.quarantine_dir / source_path.name
        
        print(f"🔄 Quarantining LaunchAgent: {source_path.name}...")
        
        try:
            shutil.move(str(source_path), str(dest_path))
            
            # Unload if it's currently loaded
            label = source_path.stem
            try:
                subprocess.run(
                    ["launchctl", "unload", str(source_path)],
                    capture_output=True,
                    timeout=5
                )
            except Exception:
                pass  # Ignore if already unloaded
            
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=0,
                stdout_tail=f"Moved {source_path} to {dest_path}",
                stderr_tail="",
                user_feedback=None
            )
        except Exception as e:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail=str(e),
                user_feedback=None
            )
    
    def _execute_open_settings_pane(self, action: Dict[str, Any]) -> ActionExecution:
        """Open System Settings to a specific pane"""
        target = action.get("target", {})
        pane = target.get("pane", "Privacy_Security")
        
        # Map pane names to URLs
        pane_urls = {
            "Privacy_Security": "x-apple.systempreferences:com.apple.preference.security?Privacy",
            "Privacy_Camera": "x-apple.systempreferences:com.apple.preference.security?Privacy_Camera",
            "Privacy_Microphone": "x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone",
            "Privacy_ScreenRecording": "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture",
            "Privacy_FullDisk": "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles",
            "Firewall": "x-apple.systempreferences:com.apple.preference.security?Firewall"
        }
        
        url = pane_urls.get(pane, pane_urls["Privacy_Security"])
        
        print(f"🔄 Opening System Settings: {pane}...")
        
        try:
            result = subprocess.run(
                ["open", url],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=result.returncode,
                stdout_tail=f"Opened {pane}",
                stderr_tail=self._tail(result.stderr, 20),
                user_feedback=None
            )
        except Exception as e:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail=str(e),
                user_feedback=None
            )
    
    def _execute_toggle_setting(self, action: Dict[str, Any]) -> ActionExecution:
        """Toggle a system setting"""
        target = action.get("target", {})
        setting = target.get("setting")
        value = target.get("value")
        
        if not setting:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail="Missing setting in target",
                user_feedback=None
            )
        
        print(f"🔄 Toggling setting: {setting} = {value}...")
        
        try:
            if setting == "firewall":
                # Toggle firewall
                state = "on" if value else "off"
                result = subprocess.run(
                    ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--setglobalstate", state],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
            elif setting == "stealth_mode":
                # Toggle stealth mode
                state = "on" if value else "off"
                result = subprocess.run(
                    ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--setstealthmode", state],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
            else:
                return ActionExecution(
                    timestamp=datetime.now(),
                    action=action,
                    exit_code=-1,
                    stdout_tail="",
                    stderr_tail=f"Unknown setting: {setting}",
                    user_feedback=None
                )
            
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=result.returncode,
                stdout_tail=self._tail(result.stdout, 20),
                stderr_tail=self._tail(result.stderr, 20),
                user_feedback=None
            )
        except Exception as e:
            return ActionExecution(
                timestamp=datetime.now(),
                action=action,
                exit_code=-1,
                stdout_tail="",
                stderr_tail=str(e),
                user_feedback=None
            )
    
    def _tail(self, text: str, lines: int) -> str:
        """Get last N lines of text"""
        text_lines = text.split('\n')
        return '\n'.join(text_lines[-lines:])

