import importlib.util
import inspect
from pathlib import Path
from typing import List, Dict, Type
import logging

from core.base_provider import BaseProvider

logger = logging.getLogger(__name__)


class ProviderDiscovery:
    """
    Auto-discovery system for scraper providers.
    Scans directories and loads all classes inheriting from BaseProvider.
    """
    
    @staticmethod
    def discover_providers(directory: str) -> Dict[str, Type[BaseProvider]]:
        """
        Discover all providers in a directory.
        
        Args:
            directory: Path to directory containing provider modules
            
        Returns:
            Dict mapping provider name to provider class
        """
        providers = {}
        dir_path = Path(directory)
        
        if not dir_path.exists():
            logger.warning(f"Provider directory not found: {directory}")
            return providers
        
        # Scan all .py files in directory
        for module_file in dir_path.glob('*.py'):
            if module_file.name.startswith('_'):
                continue
            
            try:
                module_name = module_file.stem
                provider_class = ProviderDiscovery._load_module_provider(
                    module_file,
                    module_name
                )
                
                if provider_class:
                    provider_name = provider_class.name or module_name
                    providers[provider_name] = provider_class
                    logger.info(f"Discovered provider: {provider_name} "
                              f"from {module_file.name}")
            
            except Exception as e:
                logger.error(f"Failed to load provider from {module_file}: {e}")
        
        return providers
    
    @staticmethod
    def _load_module_provider(
        module_path: Path,
        module_name: str
    ) -> Type[BaseProvider] or None:
        """
        Load a module and find BaseProvider class.
        
        Returns:
            Provider class or None if not found
        """
        # Load module
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        if not spec or not spec.loader:
            return None
        
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # Find first class inheriting from BaseProvider
        for name, obj in inspect.getmembers(module):
            if inspect.isclass(obj) and issubclass(obj, BaseProvider):
                # Skip abstract BaseProvider itself
                if obj is not BaseProvider:
                    return obj
        
        return None
    
    @staticmethod
    def load_providers_from_config(provider_config: Dict) -> Dict[str, Type[BaseProvider]]:
        """
        Load providers based on config.
        
        Config format:
        {
            "providers": {
                "tier_1": ["apollo", "clay"],
                "tier_4": ["harvester", "github"],
                "custom": true
            },
            "provider_paths": {
                "custom": "providers/custom"
            }
        }
        """
        providers = {}
        
        # Load custom scrapers if enabled
        if provider_config.get('custom'):
            custom_path = provider_config.get('provider_paths', {}).get(
                'custom',
                'providers/custom'
            )
            custom_providers = ProviderDiscovery.discover_providers(custom_path)
            providers.update(custom_providers)
        
        return providers
    
    @staticmethod
    def validate_provider(provider_class: Type[BaseProvider]) -> bool:
        """
        Validate that provider class implements required methods.
        """
        required_methods = ['_scrape']
        required_attrs = ['name']
        
        for method in required_methods:
            if not hasattr(provider_class, method):
                logger.warning(f"Provider {provider_class} missing method: {method}")
                return False
        
        for attr in required_attrs:
            if not hasattr(provider_class, attr):
                logger.warning(f"Provider {provider_class} missing attr: {attr}")
                return False
        
        return True
    
    @staticmethod
    def instantiate_provider(provider_class: Type[BaseProvider], **kwargs) -> BaseProvider:
        """
        Create instance of provider with validation.
        """
        if not ProviderDiscovery.validate_provider(provider_class):
            raise ValueError(f"Invalid provider class: {provider_class}")
        
        return provider_class(**kwargs)
