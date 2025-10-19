"""
Base validator interface for the new four-component architecture.

Validators take EnrichmentResult objects and return modified EnrichmentResult objects.
They can verify, filter, deduplicate, or enhance the data.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from ..models import EnrichmentResult


class BaseValidator(ABC):
    """
    Base class for all validators in the new architecture.
    
    Key principle: Every validator is a standalone tool that can be used independently.
    Validators can be chained together for complex validation pipelines.
    """
    
    # Metadata (override in subclasses)
    name: str = "base_validator"
    description: str = "Base validator"
    
    async def validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """
        Main validation method. Must be implemented by all validators.
        
        Args:
            result: EnrichmentResult to validate/modify
            
        Returns:
            Modified EnrichmentResult (can be the same object or a new one)
        """
        return await self._validate(result)
    
    @abstractmethod
    async def _validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """
        Override this method in subclasses to implement validation logic.
        Do NOT override validate() - use _validate() instead.
        """
        pass
    
    def can_validate(self, result: EnrichmentResult) -> bool:
        """
        Optional: Override to add conditional logic.
        Return True if this validator should run for this result, False otherwise.
        """
        return True
