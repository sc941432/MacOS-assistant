"""Main CLI interface for MacDoctor"""

import sys
import click
from rich.console import Console
from macdoctor.core.config import Config
from macdoctor.features.registry import FeatureRegistry

# Import and register features
from macdoctor.features.diagnosis import DiagnosisFeature
from macdoctor.features.privacy.feature import PrivacyFeature

console = Console()

# Initialize feature registry
_registry = FeatureRegistry()
_registry.register(DiagnosisFeature())
_registry.register(PrivacyFeature())


@click.group()
def main():
    """MacDoctor - macOS LLM Troubleshooting Assistant"""
    # Config validation happens when features are actually used, not for --help
    pass


# Register all feature commands
_registry.register_all_cli_commands(main)


if __name__ == "__main__":
    main()
