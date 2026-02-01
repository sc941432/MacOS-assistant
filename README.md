# MacDoctor - macOS LLM Troubleshooting Assistant

A modular macOS debugging assistant that collects system signals and logs, uses an LLM to propose diagnoses and safe remediation steps, and executes user-approved commands with a human-in-the-loop workflow.

## 🏗️ Project Structure

MacDoctor is organized as a **feature-based modular system**, making it easy to add new capabilities:

```
macdoctor/
├── core/              # Shared utilities (config, models)
├── features/          # Feature modules
│   └── diagnosis/    # Diagnosis feature (currently implemented)
└── cli.py            # Main CLI (auto-registers all features)
```

See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for detailed structure.

## 🚀 Installation

```bash
pip install -e .
```

## ⚙️ Configuration

Set your OpenAI API key:

```bash
export OPENAI_API_KEY=your_api_key_here
```

## 📖 Usage

### Diagnosis Feature (Current)

```bash
# Diagnose system components
macdoctor diagnose bluetooth
macdoctor diagnose wifi
macdoctor diagnose network
macdoctor diagnose system

# Diagnose applications
macdoctor diagnose app --process Safari
macdoctor diagnose app --process "Google Chrome"
macdoctor diagnose app --process "System Settings"

# Manage incidents
macdoctor incidents              # List all incidents
macdoctor show <incident_id>    # View session memory
macdoctor open <incident_id>    # Continue incident
macdoctor resolve <incident_id> # Mark resolved

# Verbose mode (see all collected data)
macdoctor diagnose wifi --verbose

# Save debug info
macdoctor diagnose wifi --save-debug
```

## ✨ Features

### Current Features

#### 1. Diagnosis Feature ✅
- **Targeted log collection**: Filters unified logs by time, severity, and component
- **Evidence compression**: Normalizes and deduplicates logs for LLM consumption
- **LLM-powered diagnosis**: Uses OpenAI to generate structured diagnoses and fix plans
- **Human-in-the-loop execution**: All commands require explicit user approval
- **Safety policies**: Blocklist/allowlist validation with risk level checking
- **Incident session management**: Tracks troubleshooting sessions with full history
- **Iterative refinement**: Re-analyzes after actions with fresh evidence

### Planned Features

- **Monitoring**: Continuous system monitoring with proactive alerting
- **Performance Analysis**: System performance profiling and optimization
- **Security Audit**: Security vulnerability scanning
- **Backup Management**: Automated backup and restore
- **Update Management**: System update tracking

See [docs/FEATURES.md](docs/FEATURES.md) for feature roadmap.

## 🏛️ Architecture

The tool follows a clean separation of concerns:

- **Core Module**: Shared utilities (config, models)
- **Feature Modules**: Self-contained feature implementations
- **Feature Registry**: Automatic CLI command registration
- **CLI**: Main entry point that registers all features

## 🔒 Safety

- High-risk commands are blocked by default
- Medium-risk commands require extra confirmation
- Blocklist prevents destructive operations
- All commands are logged in incident history

## 📚 Documentation

- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - Project organization
- [docs/FEATURES.md](docs/FEATURES.md) - Feature roadmap
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) - Development guide
- [APP_DIAGNOSIS_GUIDE.md](APP_DIAGNOSIS_GUIDE.md) - Application diagnosis guide

## 🛠️ Development

### Adding a New Feature

1. Create feature directory: `macdoctor/features/your_feature/`
2. Implement `BaseFeature` interface
3. Register in `macdoctor/cli.py`
4. See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for details

### Project Structure

The project is organized for scalability:

- **Core utilities** in `macdoctor/core/`
- **Features** in `macdoctor/features/`
- **Each feature** is self-contained and independent
- **CLI commands** auto-registered through feature system

## 📝 License

[Add your license here]

## 🤝 Contributing

[Add contribution guidelines]
