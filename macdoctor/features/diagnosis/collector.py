"""Log and metrics collector for MacDoctor"""

import subprocess
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from macdoctor.core.models import Component


class LogCollector:
    """Collects unified logs and system status"""
    
    def __init__(self, time_window_minutes: int = 20):
        self.time_window_minutes = time_window_minutes
    
    def collect_for_component(
        self, component: Component, process_name: Optional[str] = None
    ) -> Tuple[str, Dict[str, str]]:
        """
        Collect logs and status for a component.
        Returns (log_output, status_snapshots)
        """
        logs = self._collect_logs(component, process_name)
        status = self._collect_status(component, process_name)
        return logs, status
    
    def _collect_logs(
        self, component: Component, process_name: Optional[str] = None
    ) -> str:
        """Collect unified logs for component"""
        all_logs = []
        
        # Collect error/fault logs
        predicate = self._build_predicate(component, process_name)
        error_logs = self._run_log_command(predicate)
        if error_logs:
            all_logs.append("=== ERROR/FAULT LOGS ===")
            all_logs.append(error_logs)
        
        # Also collect info/warning logs for context (for all components)
        info_predicate = self._build_info_predicate(component, process_name)
        if info_predicate:
            info_logs = self._run_log_command(info_predicate)
            if info_logs:
                all_logs.append("\n=== RECENT ACTIVITY LOGS (INFO/WARNING) ===")
                all_logs.append(info_logs)
        
        return "\n".join(all_logs) if all_logs else "No logs found"
    
    def _run_log_command(self, predicate: str) -> str:
        """Run log show command with predicate"""
        cmd = [
            "log", "show",
            "--last", f"{self.time_window_minutes}m",
            "--predicate", predicate,
            "--style", "syslog"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                return result.stdout
            else:
                return f"Error collecting logs: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Error: Log collection timed out"
        except Exception as e:
            return f"Error collecting logs: {str(e)}"
    
    def _build_predicate(
        self, component: Component, process_name: Optional[str] = None
    ) -> str:
        """Build log predicate for component (errors/faults only)"""
        base_predicate = 'eventType IN {"error","fault"}'
        
        if component == Component.BLUETOOTH:
            return f'({base_predicate}) AND (process == "bluetoothd" OR subsystem CONTAINS[c] "bluetooth")'
        
        elif component == Component.WIFI:
            return f'({base_predicate}) AND (process CONTAINS "airport" OR subsystem CONTAINS[c] "wifi")'
        
        elif component == Component.NETWORK:
            return f'({base_predicate}) AND (process == "networkd" OR subsystem CONTAINS[c] "network")'
        
        elif component == Component.PROCESS:
            if process_name:
                # Escape process name for predicate
                safe_name = process_name.replace('"', '\\"')
                return f'({base_predicate}) AND process == "{safe_name}"'
            else:
                # Generic process errors
                return base_predicate
        
        else:
            # Generic system errors
            return base_predicate
    
    def _build_info_predicate(
        self, component: Component, process_name: Optional[str] = None
    ) -> str:
        """Build log predicate for info/warning logs (for context)"""
        if component == Component.BLUETOOTH:
            return f'(process == "bluetoothd" OR subsystem CONTAINS[c] "bluetooth")'
        
        elif component == Component.WIFI:
            return f'(process CONTAINS "airport" OR process CONTAINS "wifid" OR process CONTAINS "WiFiAgent" OR subsystem CONTAINS[c] "wifi")'
        
        elif component == Component.NETWORK:
            return f'(process == "networkd" OR subsystem CONTAINS[c] "network")'
        
        elif component == Component.PROCESS and process_name:
            safe_name = process_name.replace('"', '\\"')
            # Get broader activity logs for processes
            return f'(process == "{safe_name}" OR process CONTAINS "{safe_name}")'
        
        elif component == Component.SYSTEM:
            # For system, collect recent activity from common system processes
            return '(process == "kernel" OR process == "WindowServer" OR process == "launchd")'
        
        return ""
    
    def _collect_status(self, component: Component, process_name: Optional[str] = None) -> Dict[str, str]:
        """Collect status snapshots for component"""
        status = {}
        
        if component == Component.WIFI:
            # Comprehensive WiFi status
            airport_output = self._run_command([
                "/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport",
                "-I"
            ])
            status["wifi_airport"] = airport_output
            
            # Extract key WiFi info
            status["wifi_summary"] = self._extract_wifi_summary(airport_output)
            
            # Network interfaces
            status["network_interfaces"] = self._run_command([
                "ifconfig"
            ], limit_lines=100)
            
            # DNS configuration
            status["dns"] = self._run_command(["scutil", "--dns"])
            
            # WiFi daemon process status
            status["wifid_status"] = self._run_command([
                "ps", "aux"
            ], filter_process="wifid")
            
            # Network preferences
            status["network_preferences"] = self._run_command([
                "networksetup", "-listallnetworkservices"
            ])
            
            # Recent WiFi activity (last 10 minutes)
            status["wifi_recent_activity"] = self._run_command([
                "log", "show", "--last", "10m", "--predicate", 
                '(process CONTAINS "airport" OR process CONTAINS "wifid" OR subsystem CONTAINS[c] "wifi")', 
                "--style", "syslog"
            ], limit_lines=40)
        
        elif component == Component.BLUETOOTH:
            # Comprehensive Bluetooth status
            bluetooth_profiler_output = self._run_command([
                "system_profiler", "SPBluetoothDataType"
            ])
            status["bluetooth_profiler"] = bluetooth_profiler_output
            
            # Extract key info: paired devices and connection status
            status["bluetooth_devices_summary"] = self._extract_bluetooth_devices(bluetooth_profiler_output)
            
            # Bluetooth power state (system-wide)
            status["bluetooth_power_system"] = self._run_command([
                "defaults", "read", "/Library/Preferences/com.apple.Bluetooth.plist", "ControllerPowerState"
            ])
            
            # Bluetooth power state (user-level)
            status["bluetooth_power_user"] = self._run_command([
                "defaults", "read", "com.apple.Bluetooth", "ControllerPowerState"
            ])
            
            # Bluetooth daemon process status
            status["bluetoothd_status"] = self._run_command([
                "ps", "aux"
            ], filter_process="bluetoothd")
            
            # Recent Bluetooth activity summary (last 10 minutes)
            status["bluetooth_recent_activity"] = self._run_command([
                "log", "show", "--last", "10m", "--predicate", 
                'process == "bluetoothd"', "--style", "syslog"
            ], limit_lines=40)
        
        elif component == Component.NETWORK:
            # Comprehensive network status
            status["dns"] = self._run_command(["scutil", "--dns"])
            status["network_interfaces"] = self._run_command([
                "ifconfig"
            ], limit_lines=100)
            status["network_preferences"] = self._run_command([
                "networksetup", "-listallnetworkservices"
            ])
            status["networkd_status"] = self._run_command([
                "ps", "aux"
            ], filter_process="networkd")
            status["processes"] = self._run_command([
                "ps", "-axo", "pid,ppid,%cpu,%mem,comm"
            ], limit_lines=50)
        
        elif component == Component.SYSTEM:
            # System-wide status
            status["system_processes"] = self._run_command([
                "ps", "-axo", "pid,ppid,%cpu,%mem,comm"
            ], limit_lines=100)
            status["system_load"] = self._run_command([
                "uptime"
            ])
            status["memory"] = self._run_command([
                "vm_stat"
            ], limit_lines=30)
        
        elif component == Component.PROCESS:
            # Process-specific status
            if process_name:
                # Process status
                status["process_status"] = self._run_command([
                    "ps", "aux"
                ], filter_process=process_name)
                status["process_tree"] = self._run_command([
                    "ps", "-ef"
                ], filter_process=process_name)
                
                # Get process info with more details
                status["process_info"] = self._run_command([
                    "ps", "-p", process_name, "-o", "pid,ppid,%cpu,%mem,state,start,time,command"
                ] if process_name.isdigit() else [
                    "pgrep", "-f", process_name
                ])
                
                # Check if it's a GUI app and get app-specific info
                app_info = self._get_app_info(process_name)
                if app_info:
                    status.update(app_info)
                
                # Crash logs for the application
                crash_logs = self._get_crash_logs(process_name)
                if crash_logs:
                    status["crash_logs"] = crash_logs
                
                # Application logs (Console.app style)
                app_logs = self._get_application_logs(process_name)
                if app_logs:
                    status["application_logs"] = app_logs
        
        # Always include process summary
        if "processes" not in status:
            status["processes"] = self._run_command([
                "ps", "-axo", "pid,ppid,%cpu,%mem,comm"
            ], limit_lines=50)
        
        return status
    
    def _run_command(
        self, cmd: List[str], limit_lines: Optional[int] = None,
        filter_process: Optional[str] = None,
        filter_ioreg: Optional[str] = None
    ) -> str:
        """Run a command and return output"""
        try:
            # Handle shell commands with pipes
            if "|" in " ".join(cmd):
                result = subprocess.run(
                    " ".join(cmd),
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=10
                )
            else:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=10
                )
            
            output = result.stdout if result.returncode == 0 else result.stderr
            
            # Filter by process name if requested
            if filter_process:
                lines = output.split('\n')
                filtered = [line for line in lines if filter_process.lower() in line.lower()]
                output = '\n'.join(filtered)
            
            # Filter ioreg output
            if filter_ioreg:
                lines = output.split('\n')
                filtered = []
                in_match = False
                for line in lines:
                    if filter_ioreg.lower() in line.lower():
                        in_match = True
                    if in_match:
                        filtered.append(line)
                        if line.strip().endswith('>') and line.count('<') == line.count('>'):
                            in_match = False
                output = '\n'.join(filtered[:50])  # Limit ioreg output
            
            if limit_lines:
                lines = output.split('\n')[:limit_lines]
                output = '\n'.join(lines)
            
            return output if output.strip() else "No output"
        except subprocess.TimeoutExpired:
            return "Error: Command timed out"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _extract_bluetooth_devices(self, profiler_output: str) -> str:
        """Extract device connection status from system_profiler output"""
        lines = profiler_output.split('\n')
        summary = []
        in_connected = False
        in_not_connected = False
        current_device = None
        
        for line in lines:
            stripped = line.strip()
            
            # Check for section headers
            if stripped == "Connected:":
                in_connected = True
                in_not_connected = False
                summary.append("=== CONNECTED DEVICES ===")
                continue
            elif stripped == "Not Connected:":
                in_connected = False
                in_not_connected = True
                summary.append("\n=== NOT CONNECTED DEVICES (Normal if devices are off/out of range) ===")
                continue
            
            # Check if we're in a device section
            if in_connected or in_not_connected:
                # Device name (indented with colon)
                if stripped and not stripped.startswith("Address:") and not stripped.startswith("Battery") and not stripped.startswith("Minor") and not stripped.startswith("Services:") and not stripped.startswith("Vendor") and not stripped.startswith("Product") and not stripped.startswith("Firmware"):
                    if ":" in stripped and (stripped[0].isupper() or stripped.startswith("    ")):
                        if current_device:
                            summary.append("")
                        current_device = stripped
                        summary.append(f"  {stripped}")
                # Device properties
                elif current_device and any(keyword in stripped for keyword in ['Address:', 'Battery', 'Minor Type:', 'Services:', 'Vendor ID:', 'Product ID:', 'Firmware']):
                    summary.append(f"    {stripped}")
        
        if summary:
            return "\n".join(summary[:80])  # Limit total lines
        else:
            # Fallback: return key parts of profiler output
            key_lines = []
            for line in lines:
                if any(keyword in line for keyword in ['Connected:', 'Not Connected:', 'State: On', 'State: Off']):
                    key_lines.append(line.strip())
            return "\n".join(key_lines[:20]) if key_lines else "Could not parse device information"
    
    def _extract_wifi_summary(self, airport_output: str) -> str:
        """Extract key WiFi information from airport -I output"""
        lines = airport_output.split('\n')
        summary = []
        key_fields = [
            'SSID:', 'BSSID:', 'RSSI:', 'channel:', 'link auth:', 
            'link speed:', 'state:', 'op mode:', 'lastTxRate:'
        ]
        
        for line in lines:
            stripped = line.strip()
            for field in key_fields:
                if field.lower() in stripped.lower():
                    summary.append(stripped)
                    break
        
        if summary:
            return "\n".join(summary)
        else:
            # Fallback: return first few non-empty lines
            non_empty = [l.strip() for l in lines if l.strip()][:10]
            return "\n".join(non_empty) if non_empty else "No WiFi information available"
    
    def _get_app_info(self, process_name: str) -> Dict[str, str]:
        """Get application-specific information"""
        info = {}
        
        # Map common process names to app bundles
        app_map = {
            "Safari": "com.apple.Safari",
            "Google Chrome": "com.google.Chrome",
            "Chrome": "com.google.Chrome",
            "System Settings": "com.apple.systempreferences",
            "Settings": "com.apple.systempreferences",
            "Mail": "com.apple.mail",
            "Messages": "com.apple.MobileSMS",
            "Calendar": "com.apple.iCal",
            "Notes": "com.apple.Notes",
            "Photos": "com.apple.Photos",
            "Music": "com.apple.Music",
            "Terminal": "com.apple.Terminal",
            "Finder": "com.apple.finder",
        }
        
        # Try to find bundle ID
        bundle_id = None
        for key, bundle in app_map.items():
            if key.lower() in process_name.lower():
                bundle_id = bundle
                break
        
        # If not found, try to get bundle ID from running process
        if not bundle_id:
            try:
                result = subprocess.run(
                    ["osascript", "-e", f'tell application "System Events" to get bundle identifier of first process whose name contains "{process_name}"'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0 and result.stdout.strip():
                    bundle_id = result.stdout.strip()
            except:
                pass
        
        if bundle_id:
            info["app_bundle_id"] = bundle_id
            
            # Get app version
            try:
                result = subprocess.run(
                    ["defaults", "read", f"/Applications/{process_name}.app/Contents/Info.plist", "CFBundleShortVersionString"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    info["app_version"] = result.stdout.strip()
            except:
                pass
        
        # Get memory usage
        try:
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                for line in lines:
                    if process_name in line:
                        parts = line.split()
                        if len(parts) > 10:
                            info["memory_usage"] = f"{parts[3]}% memory, {parts[2]}% CPU"
                        break
        except:
            pass
        
        return info if info else None
    
    def _get_crash_logs(self, process_name: str) -> str:
        """Get recent crash logs for the application"""
        try:
            # Get crash logs from ~/Library/Logs/DiagnosticReports
            import glob
            import os
            from pathlib import Path
            
            crash_dir = Path.home() / "Library/Logs/DiagnosticReports"
            if not crash_dir.exists():
                return "No crash logs directory found"
            
            # Find recent crash logs for this process
            pattern = f"*{process_name}*"
            crash_files = sorted(
                crash_dir.glob(pattern),
                key=os.path.getmtime,
                reverse=True
            )[:5]  # Last 5 crashes
            
            if not crash_files:
                return f"No crash logs found for {process_name}"
            
            crash_summary = []
            for crash_file in crash_files:
                try:
                    with open(crash_file, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        # Extract key info (first 50 lines usually have the important stuff)
                        lines = content.split('\n')[:50]
                        crash_summary.append(f"\n=== {crash_file.name} ===")
                        crash_summary.extend(lines)
                        crash_summary.append("...")
                except Exception as e:
                    crash_summary.append(f"\nError reading {crash_file.name}: {e}")
            
            return "\n".join(crash_summary[:200])  # Limit total lines
        except Exception as e:
            return f"Error collecting crash logs: {str(e)}"
    
    def _get_application_logs(self, process_name: str) -> str:
        """Get application-specific logs from Console"""
        try:
            # Get logs for the process from last 20 minutes
            predicate = f'process == "{process_name}"'
            result = subprocess.run(
                [
                    "log", "show",
                    "--last", f"{self.time_window_minutes}m",
                    "--predicate", predicate,
                    "--style", "syslog"
                ],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0 and result.stdout.strip():
                lines = result.stdout.split('\n')[:100]  # Limit to 100 lines
                return "\n".join(lines)
        except Exception as e:
            return f"Error collecting application logs: {str(e)}"
        
        return ""

