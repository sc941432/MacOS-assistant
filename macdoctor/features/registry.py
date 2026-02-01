"""Feature registry for MacDoctor"""

from typing import Dict, Type, Optional
from abc import ABC, abstractmethod


class BaseFeature(ABC):
    """Base class for all MacDoctor features"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Feature name"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Feature description"""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """Feature version"""
        pass
    
    @abstractmethod
    def register_cli_commands(self, cli_group):
        """Register CLI commands for this feature"""
        pass


class FeatureRegistry:
    """Registry for managing features"""
    
    def __init__(self):
        self._features: Dict[str, BaseFeature] = {}
    
    def register(self, feature: BaseFeature):
        """Register a feature"""
        self._features[feature.name] = feature
    
    def get(self, name: str) -> Optional[BaseFeature]:
        """Get a feature by name"""
        return self._features.get(name)
    
    def list_features(self):
        """List all registered features"""
        return list(self._features.values())
    
    def register_all_cli_commands(self, cli_group):
        """Register CLI commands for all features"""
        for feature in self._features.values():
            feature.register_cli_commands(cli_group)

