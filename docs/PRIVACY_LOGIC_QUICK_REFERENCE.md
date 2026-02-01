# Privacy Module Logic - Quick Reference

## Core Logic Flows

### 1. Permission Collection Logic

```
START: collect_app_permissions()
│
├─► Try TCC Database Paths (in order):
│   ├─► ~/Library/Application Support/com.apple.TCC/TCC.db
│   ├─► /Library/Application Support/com.apple.TCC/TCC.db
│   └─► /private/var/db/SystemPolicyConfiguration/TCC.db
│
├─► IF TCC Database Exists:
│   ├─► Connect read-only: file:{path}?mode=ro
│   ├─► Query: SELECT service, client, auth_value FROM access WHERE client_type = 0
│   ├─► Map service names (kTCCServiceCamera → "camera")
│   ├─► Group by client (bundle_id)
│   ├─► Convert auth_value: 2=allowed, 0=denied, 1=unset
│   └─► Only include apps with non-empty permissions
│
├─► IF TCC Read Fails:
│   ├─► Try system_profiler SPApplicationsDataType
│   └─► Fallback to mdfind (app list only, no permissions)
│
└─► RETURN: List of apps with permissions field (may be empty)
```

**Key Decision Points:**
- ✅ **Success:** Return apps with actual permission data
- ⚠️ **Partial:** Return apps with permissions + apps without (empty permissions)
- ❌ **Failure:** Return apps with empty permissions + add warning to LLM prompt

### 2. LLM Prompt Construction Logic

```
START: _build_audit_prompt()
│
├─► Count apps:
│   ├─► apps_with_permissions = [app for app in apps if app.get("permissions")]
│   └─► apps_without_permissions = [app for app in apps if not app.get("permissions")]
│
├─► IF apps_with_permissions == 0:
│   └─► Add CRITICAL warning:
│       ├─► Explain TCC database protection
│       ├─► List what CAN be analyzed (background items, settings)
│       ├─► List what CANNOT be analyzed (permission grants)
│       └─► Suggest Full Disk Access for detailed analysis
│
├─► IF apps_with_permissions < total_apps:
│   └─► Add PARTIAL warning:
│       ├─► Prioritize apps with permission data
│       └─► General guidance for apps without data
│
├─► Format JSON with schema explanation:
│   ├─► Document permissions field structure
│   ├─► Explain permission types (camera, microphone, etc.)
│   └─► Note that {} means data unavailable
│
└─► RETURN: Complete prompt with data + warnings
```

**Key Decision Points:**
- **No Permissions:** Add critical warning, focus on background items/settings
- **Partial Permissions:** Add partial warning, prioritize apps with data
- **Full Permissions:** No warning needed, full analysis possible

### 3. Action Execution Logic

```
START: execute_action(action)
│
├─► Extract action_type from action dict
│
├─► Route to handler:
│   ├─► "tcc_reset" → _execute_tcc_reset()
│   │   └─► tccutil reset <Service> <BundleID>
│   │
│   ├─► "revoke_permission" → _execute_revoke_permission()
│   │   └─► Same as tcc_reset
│   │
│   ├─► "disable_login_item" → _execute_disable_login_item()
│   │   └─► osascript: delete login item
│   │
│   ├─► "quarantine_launch_agent" → _execute_quarantine_launch_agent()
│   │   ├─► Move plist to ~/.macdoctor/quarantine/
│   │   └─► launchctl unload <plist>
│   │
│   ├─► "open_settings_pane" → _execute_open_settings_pane()
│   │   └─► open "x-apple.systempreferences:..."
│   │
│   └─► "toggle_setting" → _execute_toggle_setting()
│       └─► socketfilterfw --setglobalstate/--setstealthmode
│
└─► RETURN: ActionExecution with exit_code, stdout, stderr
```

### 4. Safety Validation Logic

```
START: validate_action(action)
│
├─► Check risk level:
│   ├─► HIGH → Block if Config.ALLOW_HIGH_RISK = False
│   ├─► MEDIUM → Block if Config.ALLOW_MEDIUM_RISK = False
│   └─► LOW → Block if Config.ALLOW_LOW_RISK = False
│
├─► Check action_type:
│   ├─► "tcc_reset" → Block if danger_level = "high"
│   ├─► "quarantine_launch_agent" → Block if plist_path in system paths
│   └─► "toggle_setting" → Only allow "firewall" and "stealth_mode"
│
└─► RETURN: (is_allowed: bool, reason: str)
```

### 5. Confirmation Logic

```
START: requires_extra_confirmation(action)
│
├─► IF danger_level in ["medium", "high"]:
│   └─► RETURN: True (requires "RESET" confirmation)
│
├─► IF action_type in ["tcc_reset", "revoke_permission"]:
│   └─► RETURN: True (always confirm permission changes)
│
└─► RETURN: False (standard Yes/No confirmation)
```

## Data Structures

### App Permission Object
```python
{
    "app_name": str,           # Human-readable name
    "bundle_id": str,          # com.example.app
    "path": str,               # /Applications/App.app
    "permissions": {           # Permission grants
        "camera": "allowed",   # or "denied" or "unset"
        "microphone": "allowed",
        # ... more permissions
    }
}
```

### Background Item Object
```python
{
    "label": str,              # Service identifier
    "type": str,               # "login_item" | "launch_agent" | "launch_daemon"
    "owner_app_name": str,     # Optional: parent app name
    "owner_bundle_id": str,    # Optional: parent app bundle ID
    "plist_path": str,         # Path to plist file
    "enabled": bool,           # Is it currently enabled
    "run_at_load": bool        # Does it run at system load
}
```

### LLM Risk Item Response
```python
{
    "id": str,
    "kind": "app" | "setting" | "background_item",
    "label": str,
    "why_risky": str,
    "severity": "low" | "medium" | "high",
    "suggested_actions": [
        {
            "id": str,
            "label": str,
            "action_type": "tcc_reset" | "revoke_permission" | ...,
            "target": {
                "bundle_id": str,      # For app actions
                "service": str,         # For permission actions
                "plist_path": str,      # For launch agent actions
                # ... other target fields
            },
            "danger_level": "low" | "medium" | "high",
            "expected_effect": str
        }
    ]
}
```

## Critical Logic Checks

### ✅ Permission Collection Success Criteria
- TCC database exists AND is readable
- At least one app has non-empty permissions object
- Permission types are correctly mapped from TCC service names

### ✅ LLM Prompt Quality Criteria
- All apps include "permissions" field (even if empty)
- Warning added when permissions unavailable
- Schema explanation included for LLM understanding
- JSON is valid and parseable

### ✅ Action Safety Criteria
- Risk level checked against config
- Action-specific rules validated
- System paths blocked for quarantine actions
- Only safe settings can be toggled

### ✅ Execution Success Criteria
- Command executed with proper arguments
- Exit code captured
- Output (stdout/stderr) captured
- Execution record stored in incident history

## Common Issues & Solutions

### Issue: All permissions empty
**Cause:** TCC database requires Full Disk Access
**Solution:** 
- Check Full Disk Access is granted
- Verify database path exists
- Check database is not locked

### Issue: LLM returns invalid JSON
**Cause:** Model doesn't follow schema
**Solution:**
- JSON extraction from markdown
- Validation with Pydantic models
- Clear error messages

### Issue: Action execution fails
**Cause:** Insufficient permissions or invalid arguments
**Solution:**
- Check command syntax
- Verify bundle IDs are correct
- Check user has necessary permissions

## Verification Checklist

- [ ] TCC database readable (if Full Disk Access granted)
- [ ] Apps include permissions field
- [ ] Background items collected correctly
- [ ] System settings collected correctly
- [ ] LLM prompt includes all data
- [ ] Warnings added when permissions unavailable
- [ ] Safety validation blocks dangerous actions
- [ ] Actions execute correctly
- [ ] Incident history stores all events

