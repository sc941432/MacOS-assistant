# MacDoctor Project Structure

This document describes the project structure for MacDoctor, a modular macOS troubleshooting assistant.

## Overview

MacDoctor is organized as a feature-based modular system, making it easy to add new features while keeping the codebase organized and maintainable.

## Directory Structure

```
macdoctor/
├── __init__.py                 # Package initialization
├── cli.py                      # Main CLI entry point (registers all features)
│
├── core/                       # Core utilities and base classes
│   ├── __init__.py
│   ├── config.py              # Configuration management
│   └── models.py              # Shared data models
│
├── features/                   # Feature modules
│   ├── __init__.py
│   ├── registry.py           # Feature registry system
│   │
│   └── diagnosis/             # Diagnosis feature (Feature #1)
│       ├── __init__.py
│       ├── feature.py        # Feature class and CLI commands
│       ├── collector.py      # Log and status collection
│       ├── compressor.py     # Evidence compression
│       ├── orchestrator.py   # Workflow orchestration
│       ├── llm_service.py    # LLM integration
│       ├── incident_store.py # Session/incident storage
│       ├── executor.py        # Command execution
│       └── safety.py         # Safety and policy layer
│
└── [future features]/
    └── feature_name/
        ├── __init__.py
        ├── feature.py
        └── [feature-specific modules]
```

## Core Module (`macdoctor/core/`)

**Purpose**: Shared utilities and base classes used across all features.

### Files:
- `config.py`: Application-wide configuration (API keys, paths, settings)
- `models.py`: Shared data models (Component, Incident, RiskLevel, etc.)

**Usage**: Import from `macdoctor.core`:
```python
from macdoctor.core.config import Config
from macdoctor.core.models import Component, Incident
```

## Features Module (`macdoctor/features/`)

**Purpose**: Feature-based organization. Each feature is self-contained.

### Feature Registry (`registry.py`)
- `BaseFeature`: Abstract base class for all features
- `FeatureRegistry`: Manages feature registration and CLI command registration

### Adding a New Feature

1. Create feature directory:
   ```bash
   mkdir -p macdoctor/features/your_feature
   ```

2. Create `feature.py` implementing `BaseFeature`:
   ```python
   from macdoctor.features.registry import BaseFeature
   
   class YourFeature(BaseFeature):
       @property
       def name(self) -> str:
           return "your_feature"
       
       @property
       def description(self) -> str:
           return "Description of your feature"
       
       @property
       def version(self) -> str:
           return "1.0.0"
       
       def register_cli_commands(self, cli_group):
           @cli_group.command(name="your-command")
           def your_command():
               # Your command implementation
               pass
   ```

3. Register in `macdoctor/cli.py`:
   ```python
   from macdoctor.features.your_feature import YourFeature
   _registry.register(YourFeature())
   ```

## Current Features

### 1. Diagnosis Feature (`features/diagnosis/`)

**Purpose**: LLM-powered diagnosis and troubleshooting for macOS components.

**Components**:
- `collector.py`: Collects unified logs and system status
- `compressor.py`: Normalizes and deduplicates evidence
- `orchestrator.py`: Coordinates the diagnosis workflow
- `llm_service.py`: OpenAI integration for diagnosis
- `incident_store.py`: Manages incident/session storage
- `executor.py`: Executes commands with user confirmation
- `safety.py`: Validates commands against safety policies
- `feature.py`: Feature class and CLI command registration

**CLI Commands**:
- `macdoctor diagnose <component>` - Diagnose a component
- `macdoctor incidents` - List all incidents
- `macdoctor open <incident_id>` - Open an incident
- `macdoctor resolve <incident_id>` - Mark incident as resolved
- `macdoctor show <incident_id>` - Show incident details

## Adding New Features

### Example: Adding a "Monitoring" Feature

1. **Create feature structure**:
   ```
   macdoctor/features/monitoring/
   ├── __init__.py
   ├── feature.py
   ├── monitor.py
   └── alerts.py
   ```

2. **Implement BaseFeature**:
   ```python
   # macdoctor/features/monitoring/feature.py
   from macdoctor.features.registry import BaseFeature
   import click
   
   class MonitoringFeature(BaseFeature):
       @property
       def name(self) -> str:
           return "monitoring"
       
       def register_cli_commands(self, cli_group):
           @cli_group.command(name="monitor")
           def monitor():
               # Implementation
               pass
   ```

3. **Register in CLI**:
   ```python
   # macdoctor/cli.py
   from macdoctor.features.monitoring import MonitoringFeature
   _registry.register(MonitoringFeature())
   ```

## Benefits of This Structure

1. **Modularity**: Each feature is self-contained
2. **Scalability**: Easy to add new features without touching existing code
3. **Maintainability**: Clear separation of concerns
4. **Testability**: Features can be tested independently
5. **Reusability**: Core utilities shared across features
6. **CLI Organization**: Features register their own commands automatically

## Development Guidelines

1. **Core Module**: Only shared, feature-agnostic code
2. **Feature Modules**: Self-contained, can import from core
3. **No Cross-Feature Dependencies**: Features should not import from other features
4. **CLI Registration**: All commands registered through feature system
5. **Configuration**: Shared config in `core/config.py`, feature-specific in feature module

## Future Features (Planned)

- **Monitoring**: Continuous system monitoring and alerting
- **Performance Analysis**: System performance profiling
- **Security Audit**: Security vulnerability scanning
- **Backup Management**: Automated backup and restore
- **Update Management**: System update tracking and management

