# MacDoctor Architecture

## Overview

MacDoctor is built as a **feature-based modular system** designed for extensibility and maintainability.

## Core Principles

1. **Feature Isolation**: Each feature is self-contained
2. **Shared Core**: Common utilities in `core/` module
3. **Plugin System**: Features register themselves via `FeatureRegistry`
4. **CLI Auto-Registration**: Commands automatically available when features are registered

## Architecture Layers

### 1. Core Layer (`macdoctor/core/`)

**Purpose**: Shared, feature-agnostic utilities

**Components**:
- `config.py`: Application configuration
- `models.py`: Shared data models

**Rules**:
- No feature-specific logic
- Can be imported by any feature
- Should remain stable across features

### 2. Feature Layer (`macdoctor/features/`)

**Purpose**: Self-contained feature implementations

**Structure**:
```
features/
├── registry.py          # Feature registration system
└── <feature_name>/      # Individual feature
    ├── feature.py       # Feature class (implements BaseFeature)
    └── [modules]        # Feature-specific modules
```

**Rules**:
- Features cannot import from other features
- Features can import from `core/`
- Each feature registers its own CLI commands

### 3. CLI Layer (`macdoctor/cli.py`)

**Purpose**: Main entry point and command registration

**Flow**:
1. Initialize feature registry
2. Register all features
3. Auto-register CLI commands from features
4. Handle main CLI group

## Data Flow (Diagnosis Feature Example)

```
User Command
    ↓
CLI (macdoctor/cli.py)
    ↓
Feature Registry
    ↓
DiagnosisFeature.register_cli_commands()
    ↓
Orchestrator.start_diagnosis()
    ↓
Collector → Compressor → LLM Service
    ↓
Diagnosis → User Approval → Executor
    ↓
Incident Store (Session Memory)
```

## Adding Features

### Step 1: Create Feature Structure

```bash
mkdir -p macdoctor/features/my_feature
touch macdoctor/features/my_feature/__init__.py
touch macdoctor/features/my_feature/feature.py
```

### Step 2: Implement BaseFeature

```python
# macdoctor/features/my_feature/feature.py
from macdoctor.features.registry import BaseFeature
import click

class MyFeature(BaseFeature):
    @property
    def name(self) -> str:
        return "my_feature"
    
    @property
    def description(self) -> str:
        return "My feature description"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    def register_cli_commands(self, cli_group):
        @cli_group.command(name="my-command")
        def my_command():
            click.echo("My command executed")
```

### Step 3: Register Feature

```python
# macdoctor/cli.py
from macdoctor.features.my_feature import MyFeature
_registry.register(MyFeature())
```

### Step 4: Test

```bash
macdoctor my-command
```

## Design Patterns

### 1. Feature Registry Pattern

Features register themselves, enabling:
- Automatic CLI command discovery
- Feature versioning
- Feature metadata access

### 2. Dependency Injection

Features receive CLI group for command registration:
- Loose coupling
- Easy testing
- Flexible command structure

### 3. Core/Feature Separation

- **Core**: Stable, shared utilities
- **Features**: Independent, changeable modules

## Benefits

1. **Scalability**: Add features without modifying existing code
2. **Maintainability**: Clear boundaries and responsibilities
3. **Testability**: Features can be tested in isolation
4. **Extensibility**: Easy to add new capabilities
5. **Organization**: Clear project structure

## Future Enhancements

- Feature dependencies (if needed)
- Feature configuration system
- Feature lifecycle hooks
- Feature-specific storage
- Feature API versioning

