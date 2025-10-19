"""
Base generator interface for the new four-component architecture.

Generators create candidate data (email patterns, social handles, search queries)
from a person's information. They are standalone tools that can be used independently.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from ..models import Person, EnrichmentResult


class BaseGenerator(ABC):
    """
    Base class for all generators in the new architecture.
    
    Key principle: Every generator is a standalone tool that creates candidate data
    from person information. The Flow system can use these generators, but they
    work perfectly on their own for experimentation.
    """
    
    # Metadata (override in subclasses)
    name: str = "base_generator"
    description: str = "Base generator"
    
    async def generate(self, person: Person, result: Optional[EnrichmentResult] = None) -> EnrichmentResult:
        """
        Main generation method. Must be implemented by all generators.
        
        Args:
            person: Person object to generate candidates for
            result: Optional EnrichmentResult to add generated data to
            
        Returns:
            EnrichmentResult with generated data in raw_data
        """
        if result is None:
            result = EnrichmentResult(source=f"generator:{self.name}")
        
        generated_data = await self._generate(person)
        if generated_data:
            result.raw_data.update(generated_data)
        
        return result
    
    @abstractmethod
    async def _generate(self, person: Person) -> Dict[str, Any]:
        """
        Override this method in subclasses to implement generation logic.
        Do NOT override generate() - use _generate() instead.
        """
        pass
    
    def can_generate(self, person: Person) -> bool:
        """
        Optional: Override to add conditional logic.
        Return True if this generator should run for this person, False otherwise.
        """
        return True
