# Contributing to MacDoctor

Thank you for your interest in contributing to MacDoctor!

## Project Structure

MacDoctor uses a **feature-based modular architecture**. See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for details.

## Development Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd macdoctor
   ```

2. **Install in development mode**:
   ```bash
   pip install -e .
   ```

3. **Set up environment**:
   ```bash
   export OPENAI_API_KEY=your_key_here
   ```

## Adding a New Feature

### Step 1: Create Feature Directory

```bash
mkdir -p macdoctor/features/your_feature
```

### Step 2: Implement BaseFeature

Create `macdoctor/features/your_feature/feature.py`:

```python
from macdoctor.features.registry import BaseFeature
import click

class YourFeature(BaseFeature):
    @property
    def name(self) -> str:
        return "your_feature"
    
    @property
    def description(self) -> str:
        return "Your feature description"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    def register_cli_commands(self, cli_group):
        @cli_group.command(name="your-command")
        def your_command():
            click.echo("Your command")
```

### Step 3: Register Feature

Add to `macdoctor/cli.py`:

```python
from macdoctor.features.your_feature import YourFeature
_registry.register(YourFeature())
```

### Step 4: Test

```bash
macdoctor your-command
```

## Code Style

- Follow PEP 8
- Use type hints
- Document all public functions
- Keep features independent (no cross-feature imports)

## Testing

```bash
# Run tests (when test suite is added)
pytest

# Test specific feature
pytest macdoctor/features/diagnosis/
```

## Pull Request Process

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes
3. Test thoroughly
4. Update documentation
5. Submit pull request

## Feature Guidelines

- **Self-contained**: Features should not depend on other features
- **Core imports only**: Import from `macdoctor.core.*` for shared utilities
- **CLI registration**: Register commands in `register_cli_commands()`
- **Documentation**: Update `docs/FEATURES.md` when adding features

## Questions?

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for more details.

