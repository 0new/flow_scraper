"""
Base generator interface for the new four-component architecture.

Generators create candidate data (email patterns, social handles, search queries)
from a person's information. They are standalone tools that can be used independently.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from ..models import Person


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
    
    async def generate(self, person: Person) -> Dict[str, Any]:
        """
        Main generation method. Must be implemented by all generators.
        
        Args:
            person: Person object to generate candidates for
            
        Returns:
            Dictionary containing generated candidates with keys like:
            - email_patterns: List of email candidates
            - social_handles: List of social media handle candidates  
            - search_queries: List of search query candidates
            - websites: List of website candidates
        """
        return await self._generate(person)
    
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
