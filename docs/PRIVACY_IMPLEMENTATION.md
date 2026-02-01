# Privacy Module Implementation Documentation

## Overview

The Privacy & Permissions Copilot module extends MacDoctor to audit and manage macOS app permissions, background items, and privacy settings using LLM-powered analysis.

## Architecture

### Component Structure

```
macdoctor/features/privacy/
├── __init__.py          # Module initialization
├── collector.py         # Data collection from macOS
├── llm_backend.py      # LLM client abstraction (OpenAI/CLI)
├── llm_service.py      # Privacy-specific LLM prompts
├── executor.py          # Action execution (tccutil, etc.)
├── safety.py            # Privacy action safety validation
├── orchestrator.py      # Workflow orchestration
└── feature.py           # CLI command registration
```

## Data Collection Logic

### 1. App Permissions Collection (`collector.py`)

#### TCC Database Reading

**Location Priority:**
1. `~/Library/Application Support/com.apple.TCC/TCC.db` (user-level)
2. `/Library/Application Support/com.apple.TCC/TCC.db` (system-level)
3. `/private/var/db/SystemPolicyConfiguration/TCC.db` (system, requires root)

**Reading Process:**
```python
1. Check if database exists
2. Connect read-only using URI mode: file:{path}?mode=ro
3. Query 'access' table:
   - SELECT service, client, auth_value, auth_reason FROM access WHERE client_type = 0
   - client_type = 0 means applications (not system processes)
4. Map service names to permission types
5. Group by client (bundle_id)
6. Convert auth_value: 2=allowed, 0=denied, 1=unset
```

**Service Name Mapping:**
- `kTCCServiceCamera` → `"camera"`
- `kTCCServiceMicrophone` → `"microphone"`
- `kTCCServiceScreenRecording` → `"screen_recording"`
- `kTCCServiceFullDiskAccess` → `"full_disk"`
- `kTCCServiceLocation` → `"location"`
- `kTCCServicePhotos` → `"photos"`
- `kTCCServiceMediaLibrary` → `"medialibrary"`
- Plus 15+ other service types

**Fallback Strategy:**
- If TCC database read fails → Try `system_profiler SPApplicationsDataType`
- If that fails → Use `mdfind` to get app list
- Always include `"permissions"` field (even if empty)

**Data Structure:**
```json
{
  "app_name": "Slack",
  "bundle_id": "com.tinyspeck.slackmacgap",
  "path": "/Applications/Slack.app",
  "permissions": {
    "microphone": "allowed",
    "camera": "denied"
  }
}
```

### 2. Background Items Collection

**Sources:**
1. **Login Items** (user-level)
   - Uses `osascript` to query System Events
   - Gets list of apps that launch at login

2. **LaunchAgents** (user + system)
   - Scans `~/Library/LaunchAgents/`
   - Scans `/Library/LaunchAgents/` (read-only)
   - Parses plist files to extract:
     - Label (service name)
     - Program/ProgramArguments (executable path)
     - RunAtLoad (auto-start flag)
     - Maps back to owner app if possible

3. **LaunchDaemons** (user-level only)
   - Scans `~/Library/LaunchDaemons/`
   - Same parsing as LaunchAgents

**Data Structure:**
```json
{
  "label": "com.google.keystone.agent",
  "type": "launch_agent",
  "owner_app_name": "Google Chrome",
  "owner_bundle_id": "com.google.Chrome",
  "plist_path": "/Users/user/Library/LaunchAgents/com.google.keystone.agent.plist",
  "enabled": true,
  "run_at_load": true
}
```

### 3. System Settings Collection

**Methods:**
- **Firewall:** `/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate`
- **Stealth Mode:** `/usr/libexec/ApplicationFirewall/socketfilterfw --getstealthmode`
- **FileVault:** `fdesetup status`
- **Location Services:** `defaults read` on locationd plist
- **Analytics:** `defaults read` on DiagnosticMessagesHistory plist

**Data Structure:**
```json
{
  "firewall_enabled": false,
  "stealth_mode": false,
  "filevault_enabled": true,
  "location_services_enabled": true,
  "analytics_sharing_enabled": true
}
```

## LLM Integration Logic

### Backend Abstraction (`llm_backend.py`)

**Interface:**
```python
class LLMClient(ABC):
    def complete(role: str, prompt: str, schema: Optional[Dict] = None) -> Dict
```

**Implementations:**

1. **OpenAIBackend**
   - Uses OpenAI SDK
   - Supports `response_format={"type": "json_object"}`
   - Falls back to regular completion if format not supported
   - Extracts JSON from markdown if wrapped

2. **CliBackend**
   - For local models (e.g., Ollama)
   - Runs command via subprocess
   - Passes prompt via stdin
   - Parses JSON from stdout

### Prompt Construction (`llm_service.py`)

#### Privacy Audit Prompt

**Structure:**
1. **User Context** - Goal and technical level
2. **Data Limitation Warning** (if permissions unavailable)
3. **Data Sections:**
   - Apps and permissions (JSON with schema explanation)
   - Background/login items (JSON)
   - System settings (JSON)
4. **Task Instructions** - What LLM should do
5. **Output Schema** - Required JSON structure

**Key Logic:**
```python
# Check permission data completeness
apps_with_permissions = [app for app in apps_permissions if app.get("permissions")]
apps_without_permissions = [app for app in apps_permissions if not app.get("permissions")]

if len(apps_with_permissions) == 0:
    # Add CRITICAL warning - no permissions available
    # Explain why (TCC database protected)
    # Tell LLM what it CAN analyze (background items, settings)
    # Tell LLM what it CANNOT analyze (actual permission grants)
elif len(apps_with_permissions) < len(apps_permissions):
    # Add PARTIAL warning - some permissions missing
    # Tell LLM to prioritize apps with permission data
```

**Output Schema:**
```json
{
  "summary": "string",
  "risk_items": [
    {
      "id": "string-id",
      "kind": "app|setting|background_item",
      "label": "short name",
      "why_risky": "explanation",
      "severity": "low|medium|high",
      "suggested_actions": [
        {
          "id": "action-id",
          "label": "description",
          "action_type": "tcc_reset|revoke_permission|disable_login_item|...",
          "target": {},
          "danger_level": "low|medium|high",
          "expected_effect": "explanation"
        }
      ]
    }
  ]
}
```

## Safety Layer Logic (`safety.py`)

### Action Validation

**Risk Level Checks:**
```python
if danger_level == "high" and not Config.ALLOW_HIGH_RISK:
    return False, "High-risk actions blocked"
```

**Action-Specific Validation:**
- `tcc_reset`: Block if danger_level is "high"
- `quarantine_launch_agent`: Block if plist_path is in `/System/` or `/Library/LaunchDaemons/`
- `toggle_setting`: Only allow "firewall" and "stealth_mode"

**Confirmation Requirements:**
- Medium/High risk → Requires extra confirmation (type "RESET")
- TCC resets → Always require confirmation
- Low risk → Standard Yes/No confirmation

## Execution Logic (`executor.py`)

### Action Type Mapping

1. **`tcc_reset`**
   ```python
   tccutil reset <Service> <BundleID>
   # Service mapping: "camera" → "Camera", "full_disk" → "All"
   ```

2. **`revoke_permission`**
   - Same as `tcc_reset` (uses tccutil)

3. **`disable_login_item`**
   ```applescript
   tell application "System Events"
       delete login item "<item_name>"
   end tell
   ```

4. **`quarantine_launch_agent`**
   ```python
   1. Move plist from LaunchAgents to ~/.macdoctor/quarantine/
   2. Unload agent: launchctl unload <plist_path>
   ```

5. **`open_settings_pane`**
   ```python
   open "x-apple.systempreferences:com.apple.preference.security?Privacy_Camera"
   ```

6. **`toggle_setting`**
   ```python
   # Firewall
   /usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate on|off
   
   # Stealth mode
   /usr/libexec/ApplicationFirewall/socketfilterfw --setstealthmode on|off
   ```

## Orchestration Flow (`orchestrator.py`)

### Privacy Audit Flow

```
1. Create Incident (Component.PRIVACY)
   ↓
2. Collect Data
   - apps_permissions (TCC database + fallbacks)
   - background_items (login items + LaunchAgents)
   - settings (firewall, FileVault, etc.)
   ↓
3. Store Evidence Snapshot
   ↓
4. Build LLM Prompt
   - Include data limitation warnings if needed
   - Format JSON with schema explanation
   ↓
5. Call LLM Service
   - Get structured JSON response
   ↓
6. Parse Response
   - Validate against PrivacyAudit model
   ↓
7. Store Diagnosis
   ↓
8. Display Results
   - Show summary
   - List risk items
   - Present action menu
```

### Action Execution Flow

```
1. User selects action from risk items
   ↓
2. Extract action from diagnosis
   - risk_items[].suggested_actions[]
   - recommendations[] (for hardening)
   - items[].suggested_actions[] (for background)
   ↓
3. Safety Validation
   - Check risk level policy
   - Validate action-specific rules
   ↓
4. Get User Confirmation
   - Show action details
   - Require extra confirmation for medium/high risk
   ↓
5. Execute Action
   - Map action_type to executor method
   - Run command/subprocess
   - Capture output
   ↓
6. Store Execution Record
   - Include exit code, stdout, stderr
   - Get user feedback
   ↓
7. Continue/Exit
```

## Data Flow Diagram

```
┌─────────────────┐
│  User Command   │
│ privacy audit   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Orchestrator   │
└────────┬────────┘
         │
         ├──► Collector.collect_all()
         │    ├──► TCC Database (read-only)
         │    ├──► Login Items (osascript)
         │    ├──► LaunchAgents (plist parsing)
         │    └──► System Settings (CLI commands)
         │
         ├──► Store Evidence
         │
         ├──► LLM Service.audit()
         │    ├──► Build Prompt
         │    │    ├──► Check permission completeness
         │    │    ├──► Add warnings if needed
         │    │    └──► Format JSON with schema
         │    └──► LLM Backend.complete()
         │         ├──► OpenAI API
         │         └──► OR CLI Backend (local)
         │
         ├──► Parse Response (PrivacyAudit model)
         │
         ├──► Store Diagnosis
         │
         └──► Display Results
              │
              └──► User selects action
                   │
                   ├──► Safety Validation
                   ├──► User Confirmation
                   └──► Executor.execute_action()
                        └──► tccutil / osascript / etc.
```

## Key Design Decisions

### 1. Read-Only TCC Access
- Uses URI mode `file:{path}?mode=ro` to prevent accidental writes
- Handles database locked errors gracefully
- Falls back to alternative methods if TCC unavailable

### 2. Permission Field Always Present
- Every app object includes `"permissions"` field
- Empty `{}` means data unavailable (not missing field)
- LLM can distinguish between "no permissions" and "permissions unknown"

### 3. Structured LLM Output
- Enforces JSON schema via Pydantic models
- Validates response before processing
- Clear action types for executor mapping

### 4. Human-in-the-Loop
- All actions require explicit confirmation
- Medium/high risk actions require extra confirmation
- User feedback collected after execution

### 5. Incident History
- Full audit trail of all actions
- Evidence snapshots stored
- LLM diagnoses stored
- Action executions with results stored

## Error Handling

### TCC Database Access
- **Success:** Read permissions, include in data
- **Protected (Full Disk Access required):** 
  - Fall back to system_profiler
  - Add warning to LLM prompt
  - Still include apps (with empty permissions)

### LLM Response Parsing
- Try to extract JSON from markdown
- Validate against Pydantic models
- Raise clear errors if validation fails

### Action Execution
- Capture stdout/stderr
- Return ActionExecution with exit code
- Store in incident history for debugging

## Testing & Verification

### Verify TCC Reading
```python
from macdoctor.features.privacy.collector import PrivacyCollector
c = PrivacyCollector()
data = c.collect_all()
apps_with_perms = [a for a in data['apps_permissions'] if a.get('permissions')]
print(f"Apps with permissions: {len(apps_with_perms)}")
```

### Verify Prompt Content
```python
from macdoctor.features.privacy.llm_service import PrivacyLLMService
# Check that prompt includes permissions field
# Check that warnings are added when permissions unavailable
```

### Verify Action Execution
```python
from macdoctor.features.privacy.executor import PrivacyExecutor
# Test each action_type
# Verify safety checks work
# Verify confirmation prompts
```

## Security Considerations

1. **Read-Only Database Access:** TCC database opened in read-only mode
2. **No System Modifications:** Only user-level LaunchAgents can be quarantined
3. **Safety Layer:** All actions validated before execution
4. **Confirmation Required:** User must explicitly approve each action
5. **Incident History:** Full audit trail for accountability

## Limitations

1. **TCC Database Protection:** Requires Full Disk Access to read
2. **System-Level Items:** Cannot modify system LaunchDaemons
3. **Permission Granularity:** Some permissions grouped (e.g., "files_all" vs specific folders)
4. **LLM Dependency:** Quality of analysis depends on LLM model capabilities

## Future Enhancements

1. **Permission History:** Track permission changes over time
2. **Batch Actions:** Allow multiple actions in one confirmation
3. **Permission Profiles:** Save/restore permission configurations
4. **Real-time Monitoring:** Watch for permission changes
5. **Advanced TCC Queries:** Query specific permission types more efficiently

