"""
Base scraper interface for the new four-component architecture.

All scrapers inherit from BaseScraper and implement a simple scrape() method.
The type attribute determines the scraper category for routing and configuration.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
import time
from .models import Person, EnrichmentResult, EmailResult, SocialProfileResult


class BaseScraper(ABC):
    """
    Base class for all scrapers in the new architecture.
    
    Key principle: Every scraper is a standalone tool that can be used independently.
    The Flow system orchestrates these tools, but they work perfectly on their own.
    """
    
    # Metadata (override in subclasses)
    name: str = "base_scraper"
    description: str = "Base scraper"
    type: str = "unknown"  # "api", "search_based", "cli_tool", "apify", "direct"
    
    async def scrape(self, person: Person, context: Optional[Dict[str, Any]] = None) -> EnrichmentResult:
        """
        Main scraping method. Must be implemented by all scrapers.
        
        Args:
            person: Person object to enrich
            context: Optional context data (e.g., search results, URLs to scrape)
            
        Returns:
            EnrichmentResult with emails, twitter handles, and metadata
        """
        start_time = time.time()
        result = await self._scrape(person, context or {})
        result.execution_time = time.time() - start_time
        result.source = self.name
        return result
    
    @abstractmethod
    async def _scrape(self, person: Person, context: Dict[str, Any]) -> EnrichmentResult:
        """
        Override this method in subclasses to implement scraping logic.
        Do NOT override scrape() - use _scrape() instead.
        """
        pass
    
    def can_handle(self, person: Person) -> bool:
        """
        Optional: Override to add conditional logic.
        Return True if this scraper should run for this person, False otherwise.
        """
        return True
    
    @staticmethod
    def create_email_result(
        email: str,
        source: str,
        confidence: float,
        verified: bool = False,
        is_catch_all: bool = False,
        metadata: dict = None
    ) -> "EmailResult":
        """Helper to create EmailResult"""
        from .models import EmailResult
        return EmailResult(
            email=email,
            source=source,
            confidence=confidence,
            verified=verified,
            is_catch_all=is_catch_all,
            metadata=metadata or {}
        )
    
    @staticmethod
    def create_social_profile_result(
        platform: str,
        handle: str,
        source: str,
        confidence: float,
        url: str = "",
        name: str = "",
        bio: str = "",
        metadata: dict = None
    ) -> "SocialProfileResult":
        """Helper to create SocialProfileResult"""
        return SocialProfileResult(
            platform=platform,
            handle=handle,
            source=source,
            confidence=confidence,
            url=url,
            name=name,
            bio=bio,
            metadata=metadata or {}
        )
    
    @staticmethod
    def create_result(
        emails: List["EmailResult"] = None,
        social_profiles: List["SocialProfileResult"] = None,
        websites: List[str] = None,
        confidence: float = 0.0,
        error: str = None,
        raw_data: dict = None
    ) -> EnrichmentResult:
        """Helper to create EnrichmentResult"""
        from .models import EnrichmentResult
        return EnrichmentResult(
            emails=emails or [],
            social_profiles=social_profiles or [],
            websites=websites or [],
            confidence=confidence,
            error=error,
            raw_data=raw_data or {}
        )
