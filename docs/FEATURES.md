# MacDoctor Features Documentation

This document provides a comprehensive overview of all features implemented in MacDoctor.

---

## ✅ Implemented Features

### 1. Diagnosis Feature

**Status**: ✅ Fully Implemented and Production Ready

**Version**: 1.0.0

**Description**: LLM-powered diagnosis and troubleshooting system for macOS system components and applications. Provides intelligent analysis of system issues with actionable remediation steps.

#### Core Capabilities

1. **Component Diagnosis**
   - **Bluetooth**: Diagnose Bluetooth connectivity issues, pairing problems, device discovery failures
   - **WiFi**: Analyze WiFi connection problems, network configuration issues, signal strength
   - **Network**: Troubleshoot network connectivity, DNS issues, routing problems
   - **System**: General system health checks, kernel issues, system resource problems
   - **Process/Application**: Diagnose any running application or system process

2. **Evidence Collection**
   - **Targeted Log Collection**: Filters unified logs by time, severity, and component
   - **System Status Snapshots**: Captures current system state (processes, network interfaces, etc.)
   - **Crash Report Analysis**: Collects and analyzes recent crash reports
   - **Application-Specific Logs**: Gathers logs specific to the application being diagnosed
   - **Process Information**: CPU, memory usage, process tree relationships

3. **Intelligent Analysis**
   - **Evidence Compression**: Normalizes and deduplicates logs for efficient LLM processing
   - **LLM-Powered Diagnosis**: Uses OpenAI GPT models to generate structured diagnoses
   - **Confidence Scoring**: Provides confidence levels for each diagnosis
   - **Probable Causes**: Lists multiple potential root causes ranked by likelihood
   - **Context-Aware**: Considers user-provided symptoms and system context

4. **Actionable Remediation**
   - **Safe Command Suggestions**: Proposes remediation commands with risk assessment
   - **Manual Steps**: Provides step-by-step instructions for manual fixes
   - **Risk Level Classification**: Categorizes actions as low, medium, or high risk
   - **Rollback Notes**: Includes information for reversing changes if needed

5. **Session Management**
   - **Incident Tracking**: Creates persistent incident records for each troubleshooting session
   - **Full History**: Maintains complete audit trail of evidence, diagnoses, and actions
   - **Session Continuity**: Resume troubleshooting sessions at any time
   - **Status Management**: Track incidents as ongoing, resolved, or abandoned

6. **Safety & Security**
   - **Human-in-the-Loop**: All commands require explicit user approval
   - **Safety Policies**: Blocklist/allowlist validation with risk level checking
   - **Command Validation**: Validates commands before execution
   - **Execution Logging**: Records all executed commands with results

#### CLI Commands

```bash
# Diagnose system components
macdoctor diagnose bluetooth
macdoctor diagnose wifi
macdoctor diagnose network
macdoctor diagnose system

# Diagnose applications (any macOS app)
macdoctor diagnose app --process Safari
macdoctor diagnose app --process "Google Chrome"
macdoctor diagnose app --process "System Settings"
macdoctor diagnose process --process WindowServer

# With optional symptom description
macdoctor diagnose wifi --symptom "Slow connection speeds"
macdoctor diagnose app --process Safari --symptom "Crashes when opening certain websites"

# Verbose mode (see all collected data and LLM prompts)
macdoctor diagnose wifi --verbose

# Save debug information
macdoctor diagnose wifi --save-debug

# Manage incidents
macdoctor incidents              # List all incidents
macdoctor show <incident_id>    # View detailed incident information
macdoctor open <incident_id>     # Continue/resume an incident
macdoctor resolve <incident_id>  # Mark incident as resolved
```

#### Technical Implementation

- **Collector**: Gathers logs, system status, and crash reports
- **Compressor**: Normalizes and deduplicates evidence for LLM consumption
- **LLM Service**: Constructs prompts and interfaces with OpenAI API
- **Orchestrator**: Manages the diagnosis workflow
- **Executor**: Safely executes user-approved commands
- **Incident Store**: Persists session data in JSON format
- **Safety Layer**: Validates commands against safety policies

#### Supported Applications

MacDoctor can diagnose **any macOS application or system process**, including:
- System apps (Safari, Mail, Messages, Calendar, etc.)
- Third-party apps (Chrome, Firefox, Slack, etc.)
- System processes (WindowServer, kernel_task, launchd, etc.)
- Developer tools (Xcode, VS Code, etc.)

See [SUPPORTED_APPS.md](../SUPPORTED_APPS.md) for complete details.

---

### 2. Privacy & Permissions Copilot Feature

**Status**: ✅ Fully Implemented and Production Ready

**Version**: 1.0.0

**Description**: Comprehensive privacy auditing and management system for macOS. Analyzes app permissions, background items, and system privacy settings using LLM-powered analysis.

#### Core Capabilities

1. **Privacy Audit**
   - **Full System Audit**: Comprehensive analysis of all privacy-related settings
   - **App Permissions Analysis**: Reviews which apps have access to sensitive resources
   - **Background Items Review**: Identifies apps that launch at startup or run in background
   - **System Settings Check**: Audits firewall, FileVault, location services, and more
   - **Risk Assessment**: Categorizes privacy risks by severity (low, medium, high)

2. **App-Specific Analysis**
   - **Permission Breakdown**: Detailed explanation of what permissions an app has
   - **Risk Identification**: Highlights potential privacy concerns for specific apps
   - **Actionable Recommendations**: Suggests specific actions to improve privacy

3. **Background Items Management**
   - **Login Items Detection**: Identifies apps that launch at login
   - **LaunchAgents Analysis**: Reviews system and user LaunchAgents
   - **LaunchDaemons Review**: Checks background daemons
   - **Necessity Assessment**: Determines if background items are necessary

4. **Privacy Hardening**
   - **System-Wide Recommendations**: Provides hardening recommendations for system settings
   - **Setting Comparisons**: Shows current vs. recommended values
   - **Risk-Aware Suggestions**: Prioritizes recommendations by impact and risk

5. **Data Collection**
   - **TCC Database Reading**: Reads macOS Transparency, Consent, and Control (TCC) database
   - **Permission Mapping**: Maps TCC service names to human-readable permission types
   - **Fallback Strategies**: Uses alternative methods if TCC database is protected
   - **System Profiler Integration**: Gathers app information via system_profiler

6. **Action Execution**
   - **Permission Revocation**: Revokes app permissions using `tccutil`
   - **Login Item Management**: Adds/removes login items
   - **LaunchAgent Quarantine**: Safely disables LaunchAgents
   - **System Setting Toggles**: Enables/disables firewall, stealth mode, etc.
   - **Settings Pane Navigation**: Opens relevant System Settings panes

7. **LLM Backend Support**
   - **OpenAI Integration**: Uses OpenAI GPT models for analysis
   - **Local Model Support**: Supports local LLM backends (e.g., Ollama)
   - **Structured Output**: Enforces JSON schema for consistent responses

#### CLI Commands

```bash
# Run full privacy audit
macdoctor privacy audit

# Analyze specific app
macdoctor privacy app Safari
macdoctor privacy app "Google Chrome"

# Analyze background and login items
macdoctor privacy background

# Get privacy hardening recommendations
macdoctor privacy harden

# Use local LLM backend (e.g., Ollama)
macdoctor privacy audit --backend local --local-command "ollama run llama2"

# Verbose mode
macdoctor privacy audit --verbose

# Re-open existing privacy incident
macdoctor privacy incident <incident_id>
```

#### Permission Types Analyzed

The privacy feature analyzes the following permission types:
- **Camera**: Access to camera
- **Microphone**: Access to microphone
- **Screen Recording**: Ability to record screen
- **Full Disk Access**: Complete file system access
- **Location Services**: Access to location data
- **Photos**: Access to photo library
- **Media Library**: Access to music/media
- **Contacts**: Access to contacts
- **Calendars**: Access to calendar data
- **Reminders**: Access to reminders
- **Files and Folders**: Access to specific folders
- **Network**: Network access permissions
- And more...

#### System Settings Monitored

- **Firewall**: Application firewall status
- **Stealth Mode**: Firewall stealth mode
- **FileVault**: Disk encryption status
- **Location Services**: Location services enabled/disabled
- **Analytics Sharing**: Diagnostic and usage data sharing
- **Personalized Ads**: Personalized advertising settings
- **Auto-Join WiFi**: Automatic WiFi network joining

#### Technical Implementation

- **Collector**: Reads TCC database, login items, LaunchAgents, system settings
- **LLM Backend**: Abstracted interface supporting OpenAI and local models
- **LLM Service**: Constructs privacy-specific prompts with data completeness warnings
- **Orchestrator**: Manages privacy audit workflow
- **Executor**: Executes privacy-related actions (tccutil, osascript, etc.)
- **Safety Layer**: Validates actions before execution
- **Incident Store**: Persists privacy audit sessions

#### Safety Features

- **Read-Only Database Access**: TCC database opened in read-only mode
- **Action Validation**: All actions validated against safety policies
- **Confirmation Requirements**: Medium/high risk actions require extra confirmation
- **System Protection**: Cannot modify system-level LaunchDaemons
- **Audit Trail**: Full history of all privacy actions

See [PRIVACY_IMPLEMENTATION.md](../PRIVACY_IMPLEMENTATION.md) for detailed technical documentation.

---

## 🏗️ Core Infrastructure Features

### Feature Registry System

**Status**: ✅ Implemented

**Description**: Modular plugin system that allows features to register themselves and automatically expose CLI commands.

**Capabilities**:
- Automatic CLI command registration
- Feature versioning and metadata
- Feature isolation (features cannot import from each other)
- Extensible architecture for adding new features

### Incident Management System

**Status**: ✅ Implemented

**Description**: Persistent storage and management of troubleshooting sessions.

**Capabilities**:
- JSON-based incident storage
- Full session history tracking
- Evidence snapshots
- Diagnosis records
- Action execution logs
- Status management (ongoing, resolved, abandoned)

### Safety & Security Layer

**Status**: ✅ Implemented

**Description**: Multi-layer safety system to prevent destructive operations.

**Capabilities**:
- Command risk level assessment (low, medium, high)
- Blocklist/allowlist validation
- High-risk action blocking (configurable)
- Extra confirmation for medium/high risk actions
- Command validation before execution
- Full audit trail of all actions

### LLM Integration

**Status**: ✅ Implemented

**Description**: Flexible LLM backend system supporting multiple providers.

**Capabilities**:
- OpenAI GPT integration
- Local LLM backend support (CLI-based)
- Structured JSON output enforcement
- Prompt engineering for consistent results
- Error handling and fallback strategies

### Evidence Collection Framework

**Status**: ✅ Implemented

**Description**: Unified system for collecting system logs, status, and diagnostic information.

**Capabilities**:
- Unified log filtering and collection
- System status snapshots
- Crash report analysis
- Process information gathering
- Application-specific log collection
- Evidence compression and normalization

---

## 📊 Feature Comparison

| Feature | Status | Version | LLM Required | Safety Layer | Incident Tracking |
|---------|--------|---------|--------------|--------------|-------------------|
| Diagnosis | ✅ Implemented | 1.0.0 | Yes | Yes | Yes |
| Privacy | ✅ Implemented | 1.0.0 | Yes | Yes | Yes |
| Monitoring | 🔄 Planned | - | - | - | - |
| Performance Analysis | 🔄 Planned | - | - | - | - |
| Security Audit | 🔄 Planned | - | - | - | - |
| Backup Management | 🔄 Planned | - | - | - | - |
| Update Management | 🔄 Planned | - | - | - | - |

---

## 🔄 Planned Features

### 3. Monitoring Feature

**Status**: 🔄 Planned

**Description**: Continuous system monitoring with proactive alerting.

**Planned Capabilities**:
- Background monitoring of system health
- Alert on anomalies (high CPU, memory leaks, crashes)
- Trend analysis and reporting
- Customizable monitoring rules
- Real-time notifications
- Historical performance tracking

### 4. Performance Analysis Feature

**Status**: 🔄 Planned

**Description**: System performance profiling and optimization recommendations.

**Planned Capabilities**:
- CPU and memory profiling
- Disk I/O analysis
- Network performance metrics
- Bottleneck identification
- Optimization suggestions
- Performance baselines

### 5. Security Audit Feature

**Status**: 🔄 Planned

**Description**: Security vulnerability scanning and compliance checking.

**Planned Capabilities**:
- Security configuration audit
- Vulnerability scanning
- Compliance checking
- Security recommendations
- Threat detection
- Security policy enforcement

### 6. Backup Management Feature

**Status**: 🔄 Planned

**Description**: Automated backup and restore management.

**Planned Capabilities**:
- Backup scheduling
- Backup verification
- Restore point management
- Backup health monitoring
- Incremental backups
- Backup encryption

### 7. Update Management Feature

**Status**: 🔄 Planned

**Description**: System and application update tracking.

**Planned Capabilities**:
- Update availability checking
- Update impact analysis
- Update scheduling
- Rollback management
- Update history tracking
- Automated update installation

---

## 🚀 Feature Development Process

1. **Design**: Create feature design document
2. **Implementation**: Develop in `macdoctor/features/<feature_name>/`
3. **Testing**: Unit and integration tests
4. **Documentation**: Update this file and create feature guide
5. **Integration**: Register feature in CLI
6. **Release**: Include in version release

## 🤝 Contributing Features

To add a new feature:

1. Create feature directory under `macdoctor/features/`
2. Implement `BaseFeature` interface
3. Register in `macdoctor/cli.py`
4. Add documentation
5. Submit for review

See [PROJECT_STRUCTURE.md](../PROJECT_STRUCTURE.md) and [docs/DEVELOPMENT.md](DEVELOPMENT.md) for detailed instructions.

---

## 📚 Related Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture overview
- [DEVELOPMENT.md](DEVELOPMENT.md) - Development guide
- [PRIVACY_IMPLEMENTATION.md](../PRIVACY_IMPLEMENTATION.md) - Privacy feature technical details
- [SUPPORTED_APPS.md](../SUPPORTED_APPS.md) - Application diagnosis guide
- [PROJECT_STRUCTURE.md](../PROJECT_STRUCTURE.md) - Project organization

---

## 📝 Version History

- **v1.0.0** (Current)
  - ✅ Diagnosis Feature
  - ✅ Privacy & Permissions Copilot Feature
  - ✅ Core infrastructure (registry, incident management, safety layer)
  - ✅ LLM integration (OpenAI + local backends)
  - ✅ Evidence collection framework

---

*Last Updated: Based on current codebase analysis*
