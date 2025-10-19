"""
Unified registry for all components in the new four-component architecture.

This replaces the old orchestrator's provider management with a simple,
dictionary-based registry that can handle all component types.
"""

from typing import Dict, List, Type, Any, Optional
import logging

logger = logging.getLogger(__name__)


class Registry:
    """
    Single registry for all component types: scrapers, generators, validators, searchers.
    
    This is intentionally simple - just dictionaries with helper methods.
    No complex inheritance or magic - just straightforward component management.
    """
    
    def __init__(self):
        # Component registries
        self.scrapers: Dict[str, Any] = {}
        self.generators: Dict[str, Any] = {}
        self.validators: Dict[str, Any] = {}
        self.searchers: Dict[str, Any] = {}
        
        # Component metadata
        self.scraper_metadata: Dict[str, Dict[str, Any]] = {}
        self.generator_metadata: Dict[str, Dict[str, Any]] = {}
        self.validator_metadata: Dict[str, Dict[str, Any]] = {}
        self.searcher_metadata: Dict[str, Dict[str, Any]] = {}
    
    # Scraper management
    def register_scraper(self, name: str, scraper: Any, metadata: Optional[Dict[str, Any]] = None):
        """Register a scraper instance"""
        self.scrapers[name] = scraper
        self.scraper_metadata[name] = metadata or {}
        logger.debug(f"Registered scraper: {name}")
    
    def get_scraper(self, name: str) -> Optional[Any]:
        """Get a scraper by name"""
        return self.scrapers.get(name)
    
    def list_scrapers(self) -> List[str]:
        """List all registered scraper names"""
        return list(self.scrapers.keys())
    
    def get_scrapers_by_type(self, scraper_type: str) -> List[Any]:
        """Get all scrapers of a specific type"""
        return [
            scraper for name, scraper in self.scrapers.items()
            if getattr(scraper, 'type', 'unknown') == scraper_type
        ]
    
    # Generator management
    def register_generator(self, name: str, generator: Any, metadata: Optional[Dict[str, Any]] = None):
        """Register a generator instance"""
        self.generators[name] = generator
        self.generator_metadata[name] = metadata or {}
        logger.debug(f"Registered generator: {name}")
    
    def get_generator(self, name: str) -> Optional[Any]:
        """Get a generator by name"""
        return self.generators.get(name)
    
    def list_generators(self) -> List[str]:
        """List all registered generator names"""
        return list(self.generators.keys())
    
    # Validator management
    def register_validator(self, name: str, validator: Any, metadata: Optional[Dict[str, Any]] = None):
        """Register a validator instance"""
        self.validators[name] = validator
        self.validator_metadata[name] = metadata or {}
        logger.debug(f"Registered validator: {name}")
    
    def get_validator(self, name: str) -> Optional[Any]:
        """Get a validator by name"""
        return self.validators.get(name)
    
    def list_validators(self) -> List[str]:
        """List all registered validator names"""
        return list(self.validators.keys())
    
    # Searcher management
    def register_searcher(self, name: str, searcher: Any, metadata: Optional[Dict[str, Any]] = None):
        """Register a searcher instance"""
        self.searchers[name] = searcher
        self.searcher_metadata[name] = metadata or {}
        logger.debug(f"Registered searcher: {name}")
    
    def get_searcher(self, name: str) -> Optional[Any]:
        """Get a searcher by name"""
        return self.searchers.get(name)
    
    def list_searchers(self) -> List[str]:
        """List all registered searcher names"""
        return list(self.searchers.keys())
    
    # Utility methods
    def get_all_components(self) -> Dict[str, List[str]]:
        """Get all registered components by type"""
        return {
            'scrapers': self.list_scrapers(),
            'generators': self.list_generators(),
            'validators': self.list_validators(),
            'searchers': self.list_searchers()
        }
    
    def clear(self):
        """Clear all registries"""
        self.scrapers.clear()
        self.generators.clear()
        self.validators.clear()
        self.searchers.clear()
        self.scraper_metadata.clear()
        self.generator_metadata.clear()
        self.validator_metadata.clear()
        self.searcher_metadata.clear()
        logger.debug("Cleared all registries")
    
    def get_stats(self) -> Dict[str, int]:
        """Get registry statistics"""
        return {
            'scrapers': len(self.scrapers),
            'generators': len(self.generators),
            'validators': len(self.validators),
            'searchers': len(self.searchers),
            'total': len(self.scrapers) + len(self.generators) + len(self.validators) + len(self.searchers)
        }


# Global registry instance
registry = Registry()
