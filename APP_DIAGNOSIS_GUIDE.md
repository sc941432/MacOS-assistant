# Application Diagnosis Guide

MacDoctor can diagnose issues with macOS system apps and third-party applications.

## Supported Applications

### System Apps
- **Safari** - Web browser
- **System Settings** (or Settings) - System preferences
- **Mail** - Email client
- **Messages** - iMessage
- **Calendar** - Calendar app
- **Notes** - Notes app
- **Photos** - Photos app
- **Music** - Music app
- **Terminal** - Terminal app
- **Finder** - File manager
- **WindowServer** - Window management

### Third-Party Apps
- **Google Chrome** (or Chrome) - Web browser
- Any other application by process name

## Usage

### Basic Syntax

```bash
# Diagnose an application
macdoctor diagnose app --process <AppName>

# Or use process component (same thing)
macdoctor diagnose process --process <ProcessName>
```

### Examples

```bash
# Diagnose Safari
macdoctor diagnose app --process Safari

# Diagnose Chrome
macdoctor diagnose app --process "Google Chrome"

# Diagnose System Settings
macdoctor diagnose app --process "System Settings"

# Diagnose Mail
macdoctor diagnose app --process Mail

# Diagnose WindowServer (system process)
macdoctor diagnose process --process WindowServer

# With verbose output to see all collected data
macdoctor diagnose app --process Safari --verbose

# Save debug info to file
macdoctor diagnose app --process Safari --save-debug
```

## What Gets Collected

For each application, MacDoctor collects:

1. **Process Status**
   - Is the process running?
   - Process ID, CPU, memory usage
   - Process tree (parent/child processes)

2. **Application Information**
   - Bundle ID
   - Application version
   - Memory and CPU usage

3. **Crash Logs**
   - Recent crash reports from `~/Library/Logs/DiagnosticReports`
   - Last 5 crashes with key information

4. **Application Logs**
   - Unified logs for the application
   - Errors, warnings, and recent activity
   - Last 20 minutes of logs

5. **System Context**
   - Related system processes
   - System resource usage

## Finding Process Names

If you're not sure of the exact process name:

```bash
# List running applications
ps aux | grep -i "safari\|chrome\|mail"

# Or use Activity Monitor
# Open Activity Monitor and look at the "Process Name" column
```

Common process names:
- Safari → `Safari`
- Chrome → `Google Chrome` or `Chrome`
- Settings → `System Settings` or `System Preferences`
- Mail → `Mail`
- Messages → `Messages`

## Viewing Session Memory

After diagnosing, view the full session memory:

```bash
# List all incidents
macdoctor incidents

# Show detailed incident info
macdoctor show <incident_id>

# Show as JSON
macdoctor show <incident_id> --json
```

## Tips

1. **Be specific with symptoms**: Describe what's happening (e.g., "Safari crashes when opening certain websites")

2. **Check crash logs**: The system automatically collects crash logs, which are very helpful for diagnosis

3. **Use verbose mode**: Add `--verbose` to see exactly what data is being collected

4. **Multiple diagnoses**: Each diagnosis creates a new incident, so you can track different issues separately

