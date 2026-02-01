"""MacDoctor - macOS LLM Troubleshooting Assistant"""

__version__ = "0.1.0"

# Export core utilities for backward compatibility
from macdoctor.core.config import Config
from macdoctor.core.models import Component, IncidentStatus, RiskLevel

__all__ = ['__version__', 'Config', 'Component', 'IncidentStatus', 'RiskLevel']
