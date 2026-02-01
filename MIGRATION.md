# Migration Guide: Flat Structure to Feature-Based

## What Changed

The project has been restructured from a flat module structure to a feature-based modular architecture.

## Old Structure (Before)

```
macdoctor/
├── cli.py
├── collector.py
├── compressor.py
├── config.py
├── executor.py
├── incident_store.py
├── llm_service.py
├── models.py
├── orchestrator.py
└── safety.py
```

## New Structure (After)

```
macdoctor/
├── cli.py                    # Main CLI (registers features)
├── core/                     # Shared utilities
│   ├── config.py
│   └── models.py
└── features/                 # Feature modules
    ├── registry.py
    └── diagnosis/           # Diagnosis feature
        ├── feature.py
        ├── collector.py
        ├── compressor.py
        ├── orchestrator.py
        ├── llm_service.py
        ├── incident_store.py
        ├── executor.py
        └── safety.py
```

## Import Changes

### Old Imports (Still Work for Backward Compatibility)
```python
from macdoctor.config import Config
from macdoctor.models import Component
```

### New Imports (Recommended)
```python
from macdoctor.core.config import Config
from macdoctor.core.models import Component
```

## CLI Commands

**No changes** - All existing commands work the same:

```bash
# These all still work
macdoctor diagnose bluetooth
macdoctor incidents
macdoctor show <id>
```

## For Developers

### Adding New Features

1. Create `macdoctor/features/your_feature/`
2. Implement `BaseFeature`
3. Register in `macdoctor/cli.py`

See `PROJECT_STRUCTURE.md` for details.

### Updating Existing Code

If you have code that imports from the old structure:
- Update imports to use `macdoctor.core.*` for shared utilities
- Feature-specific code should import from `macdoctor.features.diagnosis.*`

## Benefits

1. **Modularity**: Each feature is self-contained
2. **Scalability**: Easy to add features without touching existing code
3. **Organization**: Clear separation between core and features
4. **Maintainability**: Easier to understand and modify

