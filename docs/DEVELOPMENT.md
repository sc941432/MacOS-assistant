# Development Guide

## Setup

```bash
# Install in development mode
pip install -e .

# Install development dependencies
pip install -r requirements-dev.txt  # (if you create one)
```

## Project Structure

See `PROJECT_STRUCTURE.md` for detailed structure.

## Adding a New Feature

1. **Create feature directory**:
   ```bash
   mkdir -p macdoctor/features/your_feature
   ```

2. **Create feature class**:
   ```python
   # macdoctor/features/your_feature/feature.py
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

3. **Register feature**:
   ```python
   # macdoctor/cli.py
   from macdoctor.features.your_feature import YourFeature
   _registry.register(YourFeature())
   ```

## Testing

```bash
# Run tests (when test suite is added)
pytest

# Test specific feature
pytest macdoctor/features/diagnosis/
```

## Code Style

- Follow PEP 8
- Use type hints
- Document all public functions
- Keep features independent

## Git Workflow

- `main`: Stable, production-ready code
- `develop`: Integration branch for features
- Feature branches: `feature/feature-name`

## Versioning

- Semantic versioning: `MAJOR.MINOR.PATCH`
- Features increment MINOR
- Bug fixes increment PATCH
- Breaking changes increment MAJOR

