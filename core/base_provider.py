from abc import ABC, abstractmethod
from typing import List, Optional
import time
from .models import Person, EnrichmentResult, EmailResult, SocialProfileResult


class BaseProvider(ABC):
    """
    Abstract base class for all data enrichment providers.
    Only requirement: implement scrape() method that takes Person and returns EnrichmentResult.
    
    Scrapers can use any framework/tool internally - complete flexibility.
    """
    
    # Metadata (override in subclasses)
    name: str = "base_provider"
    description: str = "Base provider"
    tier: int = 0  # 1-6 for tier classification
    data_types: List[str] = []  # ["email", "twitter", "website"]
    
    async def scrape(self, person: Person) -> EnrichmentResult:
        """
        Main scraping method. Must be implemented by all providers.
        
        Args:
            person: Person object to enrich
            
        Returns:
            EnrichmentResult with emails, twitter handles, and metadata
        """
        start_time = time.time()
        result = await self._scrape(person)
        result.execution_time = time.time() - start_time
        result.source = self.name
        return result
    
    @abstractmethod
    async def _scrape(self, person: Person) -> EnrichmentResult:
        """
        Override this method in subclasses to implement scraping logic.
        Do NOT override scrape() - use _scrape() instead.
        """
        pass
    
    def can_handle(self, person: Person) -> bool:
        """
        Optional: Override to add conditional logic.
        Return True if this provider should run for this person, False otherwise.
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
    ) -> EmailResult:
        """Helper to create EmailResult"""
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
    ) -> SocialProfileResult:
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
        emails: List[EmailResult] = None,
        social_profiles: List[SocialProfileResult] = None,
        websites: List[str] = None,
        confidence: float = 0.0,
        error: str = None,
        raw_data: dict = None
    ) -> EnrichmentResult:
        """Helper to create EnrichmentResult"""
        return EnrichmentResult(
            emails=emails or [],
            social_profiles=social_profiles or [],
            websites=websites or [],
            confidence=confidence,
            error=error,
            raw_data=raw_data or {}
        )




class BaseEngine(ABC):
    """
    Optional base class for scraping engines.
    Scrapers are NOT required to use engines - complete flexibility.
    """
    
    name: str = "base_engine"
    
    @abstractmethod
    async def fetch(self, url: str, **options) -> str:
        """Fetch page content and return HTML/text"""
        pass
    
    def parse(self, html: str, selector: str = None) -> list:
        """Parse HTML with selector (optional)"""
        return []
    
    async def close(self):
        """Cleanup resources"""
        pass
