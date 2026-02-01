# Supported Applications

MacDoctor can diagnose **any macOS application or system process**, not just the ones listed below. The system works dynamically to detect and diagnose any running process.

## Pre-Configured Apps (Bundle ID Mapping)

These apps have explicit bundle ID mappings for faster detection:

### System Apps
- **Safari** (`com.apple.Safari`) - Web browser
- **System Settings** / **Settings** (`com.apple.systempreferences`) - System preferences
- **Mail** (`com.apple.mail`) - Email client
- **Messages** (`com.apple.MobileSMS`) - iMessage
- **Calendar** (`com.apple.iCal`) - Calendar app
- **Notes** (`com.apple.Notes`) - Notes app
- **Photos** (`com.apple.Photos`) - Photos app
- **Music** (`com.apple.Music`) - Music app
- **Terminal** (`com.apple.Terminal`) - Terminal app
- **Finder** (`com.apple.finder`) - File manager

### Third-Party Apps
- **Google Chrome** / **Chrome** (`com.google.Chrome`) - Web browser

## How It Works for ANY App

MacDoctor uses a **two-tier detection system**:

1. **First**: Checks the pre-configured list (faster)
2. **Fallback**: Uses `osascript` to dynamically detect bundle IDs from running processes

This means **you can diagnose ANY application**, even if it's not in the pre-configured list!

## Examples of Other System Apps You Can Diagnose

### Built-in macOS Apps

```bash
# System Utilities
macdoctor diagnose app --process "Activity Monitor"
macdoctor diagnose app --process "Disk Utility"
macdoctor diagnose app --process "Console"
macdoctor diagnose app --process "Time Machine"
macdoctor diagnose app --process "Migration Assistant"

# Creative Apps
macdoctor diagnose app --process "Final Cut Pro"
macdoctor diagnose app --process "Logic Pro"
macdoctor diagnose app --process "GarageBand"
macdoctor diagnose app --process "iMovie"
macdoctor diagnose app --process "Keynote"
macdoctor diagnose app --process "Pages"
macdoctor diagnose app --process "Numbers"

# Developer Tools
macdoctor diagnose app --process "Xcode"
macdoctor diagnose app --process "Visual Studio Code"
macdoctor diagnose app --process "Sublime Text"

# Communication
macdoctor diagnose app --process "FaceTime"
macdoctor diagnose app --process "Zoom"
macdoctor diagnose app --process "Slack"
macdoctor diagnose app --process "Microsoft Teams"

# System Processes
macdoctor diagnose process --process "WindowServer"
macdoctor diagnose process --process "kernel_task"
macdoctor diagnose process --process "launchd"
macdoctor diagnose process --process "Dock"
macdoctor diagnose process --process "loginwindow"
```

### Third-Party Apps

```bash
# Browsers
macdoctor diagnose app --process "Firefox"
macdoctor diagnose app --process "Opera"
macdoctor diagnose app --process "Brave Browser"
macdoctor diagnose app --process "Microsoft Edge"

# Productivity
macdoctor diagnose app --process "Microsoft Word"
macdoctor diagnose app --process "Microsoft Excel"
macdoctor diagnose app --process "Adobe Photoshop"
macdoctor diagnose app --process "Adobe Illustrator"

# Any other app!
macdoctor diagnose app --process "YourAppName"
```

## Finding the Correct Process Name

If you're not sure of the exact process name:

### Method 1: Activity Monitor
1. Open **Activity Monitor** (Applications > Utilities)
2. Look at the **"Process Name"** column
3. Use that exact name

### Method 2: Terminal Command
```bash
# List all running processes
ps aux | grep -i "appname"

# Or list all GUI applications
ps aux | grep -i "\.app"

# Find a specific app
ps aux | grep -i safari
```

### Method 3: Check Running Applications
```bash
# List all running applications
osascript -e 'tell application "System Events" to get name of every process whose background only is false'
```

## What Gets Collected for Any App

For **any application** (whether pre-configured or not), MacDoctor collects:

1. **Process Status**
   - Is the process running?
   - Process ID, CPU, memory usage
   - Process tree (parent/child processes)

2. **Application Information** (if bundle ID found)
   - Bundle ID (auto-detected)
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

## Usage Examples

### Basic Usage
```bash
# Diagnose any app by process name
macdoctor diagnose app --process "AppName"

# Diagnose system process
macdoctor diagnose process --process "ProcessName"
```

### With Verbose Output
```bash
# See all collected data
macdoctor diagnose app --process "Safari" --verbose

# Save debug info to file
macdoctor diagnose app --process "Safari" --save-debug
```

### With Symptom Description
```bash
# Provide context about the issue
macdoctor diagnose app --process "Safari" --symptom "Crashes when opening certain websites"
```

## Tips

1. **Use exact process names**: The process name must match exactly (case-insensitive)
2. **Quotes for spaces**: Use quotes if the app name has spaces: `"Google Chrome"`
3. **Check Activity Monitor**: If unsure, check Activity Monitor for the exact name
4. **System processes**: Use `process` component for system processes, `app` for GUI apps
5. **Verbose mode**: Use `--verbose` to see exactly what data is collected

## Adding More Pre-Configured Apps

To add more apps to the pre-configured list, edit:
`macdoctor/features/diagnosis/collector.py`

Add to the `app_map` dictionary around line 397:
```python
app_map = {
    "YourApp": "com.yourcompany.yourapp",
    # ... existing apps
}
```

But remember: **You don't need to add apps to the list** - MacDoctor will work with any app automatically!

## Troubleshooting

### App Not Found
If you get "process not found":
1. Make sure the app is running
2. Check the exact process name in Activity Monitor
3. Try with quotes if the name has spaces

### No Bundle ID Detected
If bundle ID detection fails:
- MacDoctor will still collect process info, logs, and crash reports
- The diagnosis will work, just without app-specific metadata

### System Processes
For system processes (like `WindowServer`, `kernel_task`), use:
```bash
macdoctor diagnose process --process "WindowServer"
```

