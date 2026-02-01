"""Privacy data collector for MacDoctor"""

import subprocess
import json
import plistlib
from pathlib import Path
from typing import Dict, List, Optional, Any
from macdoctor.core.models import AppPermission, BackgroundItem, PrivacySettings


class PrivacyCollector:
    """Collects privacy-related data from macOS"""
    
    def __init__(self):
        self.home_dir = Path.home()
        self.library_dir = self.home_dir / "Library"
    
    def collect_all(self) -> Dict[str, Any]:
        """Collect all privacy-related data"""
        return {
            "apps_permissions": self.collect_app_permissions(),
            "background_items": self.collect_background_items(),
            "settings": self.collect_privacy_settings()
        }
    
    def collect_app_permissions(self) -> List[Dict[str, Any]]:
        """
        Collect app permissions from TCC database.
        Returns list of app permission dictionaries.
        """
        apps = []
        tcc_apps = []
        
        # Try to read TCC database (read-only)
        # TCC database locations (varies by macOS version)
        tcc_db_paths = [
            Path.home() / "Library/Application Support/com.apple.TCC/TCC.db",
            Path("/Library/Application Support/com.apple.TCC/TCC.db"),
            Path("/private/var/db/SystemPolicyConfiguration/TCC.db"),  # System-level (requires root)
        ]
        
        tcc_read_success = False
        last_error = None
        import sqlite3
        for tcc_db_path in tcc_db_paths:
            if tcc_db_path.exists():
                try:
                    tcc_apps = self._read_tcc_database(tcc_db_path)
                    if tcc_apps:
                        tcc_read_success = True
                        apps.extend(tcc_apps)
                        break  # Successfully read, no need to try other paths
                except sqlite3.OperationalError as e:
                    # Database locked or inaccessible (requires Full Disk Access)
                    last_error = f"TCC database at {tcc_db_path} is protected (requires Full Disk Access): {e}"
                    continue
                except Exception as e:
                    # Other errors
                    last_error = f"Error reading TCC database at {tcc_db_path}: {e}"
                    continue
        
        # Store error info for verbose mode (could be added to metadata)
        if not tcc_read_success and last_error:
            # In a real implementation, you might want to log this or return it
            pass
        
        # If TCC reading failed, try alternative methods
        if not tcc_read_success:
            # Try using tccutil to list permissions (limited but better than nothing)
            apps.extend(self._collect_permissions_via_tccutil())
        
        # Separate apps with permissions from those without
        apps_with_permissions = [app for app in apps if app.get("permissions")]
        apps_without_permissions = [app for app in apps if not app.get("permissions")]
        
        # If we have apps with permissions, prioritize those
        # But also include apps without permissions if TCC reading failed
        if apps_with_permissions:
            # We have some permission data - return those plus merge with system apps
            result = apps_with_permissions.copy()
            seen_bundle_ids = {app.get("bundle_id", "") for app in result if app.get("bundle_id")}
            
            # Add apps without permissions if they're not already in the list
            for app in apps_without_permissions:
                bundle_id = app.get("bundle_id", "")
                if bundle_id and bundle_id not in seen_bundle_ids:
                    result.append(app)
                    seen_bundle_ids.add(bundle_id)
            
            return result
        
        # If no permissions were read at all, get system apps and return them
        # They'll have empty permissions, but the LLM will be informed about this limitation
        system_apps = self._collect_permissions_via_system()
        seen_bundle_ids = {app.get("bundle_id", "") for app in apps if app.get("bundle_id")}
        
        for sys_app in system_apps:
            bundle_id = sys_app.get("bundle_id", "")
            if bundle_id and bundle_id not in seen_bundle_ids:
                apps.append(sys_app)
                seen_bundle_ids.add(bundle_id)
        
        return apps
    
    def _read_tcc_database(self, db_path: Path) -> List[Dict[str, Any]]:
        """Read TCC database (read-only)"""
        apps = []
        
        try:
            # Use sqlite3 to read the database
            import sqlite3
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cursor = conn.cursor()
            
            # Check if access table exists (different macOS versions have different schemas)
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='access'")
            if not cursor.fetchone():
                conn.close()
                return apps  # Table doesn't exist
            
            # Query access table - try different column names for different macOS versions
            try:
                cursor.execute("""
                    SELECT service, client, auth_value, auth_reason
                    FROM access
                    WHERE client_type = 0
                """)
            except sqlite3.OperationalError:
                # Try alternative schema
                try:
                    cursor.execute("""
                        SELECT service, client, allowed, prompt_count
                        FROM access
                        WHERE client_type = 0
                    """)
                except sqlite3.OperationalError:
                    conn.close()
                    return apps
            
            # Map service names to permission types
            # Include all common TCC services
            service_map = {
                "kTCCServiceCamera": "camera",
                "kTCCServiceMicrophone": "microphone",
                "kTCCServiceScreenRecording": "screen_recording",
                "kTCCServiceFullDiskAccess": "full_disk",
                "kTCCServiceLocation": "location",
                "kTCCServiceContacts": "contacts",
                "kTCCServiceCalendar": "calendar",
                "kTCCServiceReminders": "reminders",
                "kTCCServicePhotos": "photos",
                "kTCCServiceSystemExtension": "system_extension",
                "kTCCServiceFilesAll": "files_all",
                "kTCCServiceFilesDownloadsFolder": "files_downloads",
                "kTCCServiceFilesDocumentsFolder": "files_documents",
                "kTCCServiceMediaLibrary": "medialibrary",
                "kTCCServiceAppleEvents": "appleevents",
                "kTCCServiceBluetoothAlways": "bluetoothalways",
                "kTCCServiceFocusStatus": "focusstatus",
                "kTCCServiceLiverpool": "liverpool",
                "kTCCServiceUbiquity": "ubiquity",
                "kTCCServiceFileProviderDomain": "fileproviderdomain",
                "kTCCServiceSystemPolicyAppData": "systempolicyappdata",
                "kTCCServiceSystemPolicyDesktopFolder": "systempolicydesktopfolder",
                "kTCCServiceSystemPolicyDocumentsFolder": "systempolicydocumentsfolder",
                "kTCCServiceSystemPolicyDownloadsFolder": "systempolicydownloadsfolder",
                "kTCCServiceWebBrowserPublicKeyCredential": "webbrowserpublickeycredential",
            }
            
            # Group by client (bundle_id)
            app_perms = {}
            for row in cursor.fetchall():
                if len(row) >= 2:
                    service = row[0]
                    client = row[1]
                    # Handle different column orders
                    if len(row) >= 3:
                        auth_value = row[2] if isinstance(row[2], int) else (2 if row[2] else 0)
                    else:
                        auth_value = 2  # Default to allowed if we can't determine
                    
                    permission_type = service_map.get(service, service.replace("kTCCService", "").lower())
                    
                    if client and client not in app_perms:
                        app_perms[client] = {
                            "bundle_id": client,
                            "permissions": {}
                        }
                    
                    # Map auth_value: 0=denied, 1=unknown, 2=allowed
                    if auth_value == 2:
                        app_perms[client]["permissions"][permission_type] = "allowed"
                    elif auth_value == 0:
                        app_perms[client]["permissions"][permission_type] = "denied"
                    else:
                        app_perms[client]["permissions"][permission_type] = "unset"
            
            conn.close()
            
            # Convert to app format
            for bundle_id, data in app_perms.items():
                # Only include apps that have at least one permission
                if data["permissions"]:
                    # Try to get app name and path
                    app_name = self._get_app_name_from_bundle_id(bundle_id)
                    app_path = self._get_app_path_from_bundle_id(bundle_id)
                    
                    apps.append({
                        "app_name": app_name or bundle_id,
                        "bundle_id": bundle_id,
                        "path": app_path or "",
                        "permissions": data["permissions"]
                    })
        
        except Exception as e:
            # Database might be locked or inaccessible (requires Full Disk Access)
            # This is expected on macOS - TCC database is protected
            # Re-raise to let caller know it failed
            import sqlite3
            if isinstance(e, sqlite3.OperationalError):
                raise  # Re-raise operational errors
            raise  # Re-raise other errors
        
        return apps
    
    def _collect_permissions_via_tccutil(self) -> List[Dict[str, Any]]:
        """Try to collect permissions using system_profiler and other methods"""
        apps = []
        
        # Use system_profiler to get app information with some permission hints
        try:
            result = subprocess.run(
                ["system_profiler", "SPApplicationsDataType", "-json"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                try:
                    profiler_data = json.loads(result.stdout)
                    if "SPApplicationsDataType" in profiler_data:
                        for app_list in profiler_data["SPApplicationsDataType"]:
                            for app_info in app_list.get("_items", []):
                                bundle_id = app_info.get("bundle_id", "")
                                app_name = app_info.get("_name", "")
                                app_path = app_info.get("path", "")
                                
                                if bundle_id:
                                    # system_profiler doesn't give us permissions directly,
                                    # but we can at least create the app entry
                                    # Permissions will need to come from TCC or be empty
                                    apps.append({
                                        "app_name": app_name or bundle_id,
                                        "bundle_id": bundle_id,
                                        "path": app_path or "",
                                        "permissions": {}  # Will be empty - TCC is required for actual permissions
                                    })
                except json.JSONDecodeError:
                    pass
        except Exception:
            pass
        
        return apps
    
    def _collect_permissions_via_system(self) -> List[Dict[str, Any]]:
        """Collect permissions using system commands"""
        apps = []
        
        # Get list of installed applications
        try:
            result = subprocess.run(
                ["mdfind", "kMDItemKind == 'Application'"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                app_paths = result.stdout.strip().split('\n')
                
                for app_path in app_paths[:100]:  # Limit to first 100 apps
                    if not app_path:
                        continue
                    
                    try:
                        # Get bundle ID
                        bundle_id = self._get_bundle_id_from_path(app_path)
                        if not bundle_id:
                            continue
                        
                        # Get app name
                        app_name = Path(app_path).stem.replace('.app', '')
                        
                        # Check permissions (we can't easily get all permissions without TCC DB)
                        # But we can at least list the app
                        apps.append({
                            "app_name": app_name,
                            "bundle_id": bundle_id,
                            "path": app_path,
                            "permissions": {}  # Will be populated if TCC DB is readable
                        })
                    except Exception:
                        continue
        
        except Exception:
            pass
        
        return apps
    
    def _get_bundle_id_from_path(self, app_path: str) -> Optional[str]:
        """Get bundle ID from app path"""
        try:
            info_plist = Path(app_path) / "Contents" / "Info.plist"
            if info_plist.exists():
                with open(info_plist, 'rb') as f:
                    plist_data = plistlib.load(f)
                    return plist_data.get("CFBundleIdentifier")
        except Exception:
            pass
        return None
    
    def _get_app_name_from_bundle_id(self, bundle_id: str) -> Optional[str]:
        """Get app name from bundle ID"""
        try:
            # Try to find app by bundle ID
            result = subprocess.run(
                ["mdfind", f"kMDItemCFBundleIdentifier == '{bundle_id}'"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0 and result.stdout.strip():
                app_path = result.stdout.strip().split('\n')[0]
                return Path(app_path).stem.replace('.app', '')
        except Exception:
            pass
        return None
    
    def _get_app_path_from_bundle_id(self, bundle_id: str) -> Optional[str]:
        """Get app path from bundle ID"""
        try:
            result = subprocess.run(
                ["mdfind", f"kMDItemCFBundleIdentifier == '{bundle_id}'"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().split('\n')[0]
        except Exception:
            pass
        return None
    
    def collect_background_items(self) -> List[Dict[str, Any]]:
        """Collect background/login items"""
        items = []
        
        # Collect login items
        items.extend(self._collect_login_items())
        
        # Collect LaunchAgents
        items.extend(self._collect_launch_agents())
        
        # Collect LaunchDaemons (user-level only)
        items.extend(self._collect_launch_daemons())
        
        # Collect background items (Ventura+)
        items.extend(self._collect_background_items_modern())
        
        return items
    
    def _collect_login_items(self) -> List[Dict[str, Any]]:
        """Collect login items"""
        items = []
        
        try:
            # Use osascript to get login items
            script = '''
            tell application "System Events"
                get the name of every login item
            end tell
            '''
            
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                # Parse output (comma-separated list)
                login_item_names = [name.strip() for name in result.stdout.strip().split(',')]
                
                for name in login_item_names:
                    if name:
                        items.append({
                            "label": name,
                            "type": "login_item",
                            "owner_app_name": name,
                            "enabled": True,
                            "run_at_load": True
                        })
        except Exception:
            pass
        
        return items
    
    def _collect_launch_agents(self) -> List[Dict[str, Any]]:
        """Collect LaunchAgents"""
        items = []
        
        # Check user-level LaunchAgents
        user_agents_dir = self.library_dir / "LaunchAgents"
        if user_agents_dir.exists():
            for plist_file in user_agents_dir.glob("*.plist"):
                try:
                    item = self._parse_launch_plist(plist_file, "launch_agent")
                    if item:
                        items.append(item)
                except Exception:
                    continue
        
        # Check system-level LaunchAgents (read-only)
        system_agents_dir = Path("/Library/LaunchAgents")
        if system_agents_dir.exists():
            for plist_file in system_agents_dir.glob("*.plist"):
                try:
                    item = self._parse_launch_plist(plist_file, "launch_agent")
                    if item:
                        items.append(item)
                except Exception:
                    continue
        
        return items
    
    def _collect_launch_daemons(self) -> List[Dict[str, Any]]:
        """Collect LaunchDaemons (user-level only)"""
        items = []
        
        # Check user-level LaunchDaemons
        user_daemons_dir = self.library_dir / "LaunchDaemons"
        if user_daemons_dir.exists():
            for plist_file in user_daemons_dir.glob("*.plist"):
                try:
                    item = self._parse_launch_plist(plist_file, "launch_daemon")
                    if item:
                        items.append(item)
                except Exception:
                    continue
        
        return items
    
    def _collect_background_items_modern(self) -> List[Dict[str, Any]]:
        """Collect background items (macOS Ventura+)"""
        items = []
        
        try:
            # Try to get background items via system_profiler or other methods
            # This is a placeholder - actual implementation may vary
            pass
        except Exception:
            pass
        
        return items
    
    def _parse_launch_plist(self, plist_path: Path, item_type: str) -> Optional[Dict[str, Any]]:
        """Parse a LaunchAgent/LaunchDaemon plist file"""
        try:
            with open(plist_path, 'rb') as f:
                plist_data = plistlib.load(f)
            
            label = plist_data.get("Label", plist_path.stem)
            program = plist_data.get("Program") or (plist_data.get("ProgramArguments", [""])[0] if plist_data.get("ProgramArguments") else "")
            run_at_load = plist_data.get("RunAtLoad", True)
            
            # Try to identify owner app
            owner_app = None
            owner_bundle_id = None
            
            if program:
                program_path = Path(program)
                if program_path.exists():
                    # Check if it's inside an app bundle
                    app_bundle = program_path
                    while app_bundle.parent != app_bundle:
                        if app_bundle.suffix == ".app":
                            owner_app = app_bundle.stem
                            owner_bundle_id = self._get_bundle_id_from_path(str(app_bundle))
                            break
                        app_bundle = app_bundle.parent
            
            return {
                "label": label,
                "type": item_type,
                "owner_app_name": owner_app,
                "owner_bundle_id": owner_bundle_id,
                "plist_path": str(plist_path),
                "enabled": True,
                "run_at_load": run_at_load
            }
        except Exception:
            return None
    
    def collect_privacy_settings(self) -> Dict[str, Any]:
        """Collect privacy-related system settings"""
        settings = {}
        
        # Firewall status
        try:
            result = subprocess.run(
                ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getglobalstate"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                settings["firewall_enabled"] = "enabled" in result.stdout.lower()
            
            # Stealth mode
            result = subprocess.run(
                ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getstealthmode"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                settings["stealth_mode"] = "enabled" in result.stdout.lower()
        except Exception:
            pass
        
        # FileVault status
        try:
            result = subprocess.run(
                ["fdesetup", "status"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                settings["filevault_enabled"] = "on" in result.stdout.lower()
        except Exception:
            pass
        
        # Location services (approximate check)
        try:
            result = subprocess.run(
                ["defaults", "read", "/var/db/locationd/Library/Preferences/ByHost/com.apple.locationd.plist", "LocationServicesEnabled"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                settings["location_services_enabled"] = result.stdout.strip() == "1"
        except Exception:
            pass
        
        # Analytics sharing
        try:
            result = subprocess.run(
                ["defaults", "read", "/Library/Application Support/CrashReporter/DiagnosticMessagesHistory.plist", "AutoSubmit"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                settings["analytics_sharing_enabled"] = result.stdout.strip() == "1"
        except Exception:
            pass
        
        return settings
    
    def collect_app_permissions_for_app(self, app_name_or_bundle_id: str) -> Optional[Dict[str, Any]]:
        """Collect permissions for a specific app"""
        all_apps = self.collect_app_permissions()
        
        # Try to find by app name or bundle ID
        for app in all_apps:
            if (app.get("app_name", "").lower() == app_name_or_bundle_id.lower() or
                app.get("bundle_id", "").lower() == app_name_or_bundle_id.lower()):
                return app
        
        return None

