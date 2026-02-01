# Quick Start Guide

## Installation

If not already installed, install MacDoctor in development mode:

```bash
cd "/Users/sahil/Desktop/MacOS assistant"
pip3 install -e .
```

Make sure your Python user bin directory is in PATH:
```bash
export PATH="$HOME/Library/Python/3.9/bin:$PATH"
```

Add to `~/.zshrc` to make it permanent:
```bash
echo 'export PATH="$HOME/Library/Python/3.9/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

## Configuration

Set your OpenAI API key:

```bash
export OPENAI_API_KEY=your_api_key_here
```

Or add to `~/.zshrc`:
```bash
echo 'export OPENAI_API_KEY=your_api_key_here' >> ~/.zshrc
source ~/.zshrc
```

## Running MacDoctor

### Basic Usage

```bash
# Show help
macdoctor --help

# List all commands
macdoctor --help

# Diagnose a component
macdoctor diagnose bluetooth
macdoctor diagnose wifi
macdoctor diagnose network
macdoctor diagnose system

# Diagnose an application
macdoctor diagnose app --process Safari
macdoctor diagnose app --process "Google Chrome"
macdoctor diagnose app --process "System Settings"
```

### Advanced Usage

```bash
# Verbose mode (see all collected data)
macdoctor diagnose wifi --verbose

# Save debug info to file
macdoctor diagnose wifi --save-debug

# With symptom description
macdoctor diagnose bluetooth --symptom "My headphones won't connect"

# List all incidents
macdoctor incidents

# View incident details (session memory)
macdoctor show <incident_id>

# Continue an incident
macdoctor open <incident_id>

# Mark incident as resolved
macdoctor resolve <incident_id>
```

### Example Workflow

1. **Start a diagnosis**:
   ```bash
   macdoctor diagnose wifi
   ```

2. **Describe the problem** (when prompted):
   ```
   WiFi keeps disconnecting randomly
   ```

3. **Review the diagnosis** and suggested actions

4. **Select an action** by number (1, 2, 3, etc.)

5. **Confirm command execution** when prompted

6. **Provide feedback** (better/same/worse)

7. **Continue or quit** as needed

## Troubleshooting

### Command Not Found

If `macdoctor` command is not found:

```bash
# Check if installed
pip3 show macdoctor

# Reinstall
pip3 install -e .

# Check PATH
echo $PATH | grep -i python

# Add to PATH if needed
export PATH="$HOME/Library/Python/3.9/bin:$PATH"
```

### API Key Error

If you see "OPENAI_API_KEY environment variable not set":

```bash
# Set it temporarily
export OPENAI_API_KEY=your_key_here

# Or add to ~/.zshrc for permanent
echo 'export OPENAI_API_KEY=your_key_here' >> ~/.zshrc
source ~/.zshrc
```

### Import Errors

If you see import errors after restructuring:

```bash
# Reinstall the package
pip3 uninstall macdoctor
pip3 install -e .
```

## Development Mode

If you're developing and want to test changes:

```bash
# Install in editable mode (already done with -e)
pip3 install -e .

# Run directly with Python
python3 -m macdoctor.cli --help

# Or use the installed command
macdoctor --help
```

## Next Steps

- See `README.md` for full documentation
- See `PROJECT_STRUCTURE.md` for project organization
- See `docs/FEATURES.md` for feature roadmap
- See `APP_DIAGNOSIS_GUIDE.md` for app diagnosis details

