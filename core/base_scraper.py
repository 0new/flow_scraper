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
    
    async def scrape(self, person: Person, result: Optional[EnrichmentResult] = None) -> EnrichmentResult:
        """
        Main scraping method. Must be implemented by all scrapers.
        
        Args:
            person: Person object to enrich
            result: Optional EnrichmentResult to add scraped data to
            
        Returns:
            EnrichmentResult with emails, social profiles, and metadata
        """
        if result is None:
            result = EnrichmentResult(source=f"scraper:{self.name}")
        
        start_time = time.time()
        scraper_result = await self._scrape(person, result.raw_data)
        
        # Merge results
        result = self._merge_results(result, scraper_result)
        result.execution_time = time.time() - start_time
        result.source = self.name
        
        return result
    
    @abstractmethod
    async def _scrape(self, person: Person, raw_data: Dict[str, Any]) -> EnrichmentResult:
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
    
    def _merge_results(self, result1: EnrichmentResult, result2: EnrichmentResult) -> EnrichmentResult:
        """Merge two EnrichmentResult objects"""
        # Merge emails (dedup by email address)
        existing_emails = {e.email: e for e in result1.emails}
        for email in result2.emails:
            if email.email not in existing_emails:
                result1.emails.append(email)
            else:
                # Update if higher confidence
                existing = existing_emails[email.email]
                if email.confidence > existing.confidence:
                    result1.emails[result1.emails.index(existing)] = email
        
        # Merge social profiles (dedup by platform and handle)
        existing_social = {(s.platform, s.handle): s for s in result1.social_profiles}
        for social in result2.social_profiles:
            key = (social.platform, social.handle)
            if key not in existing_social:
                result1.social_profiles.append(social)
            else:
                # Update if higher confidence
                existing = existing_social[key]
                if social.confidence > existing.confidence:
                    result1.social_profiles[result1.social_profiles.index(existing)] = social
        
        # Merge websites
        result1.websites.extend([w for w in result2.websites if w not in result1.websites])
        
        # Merge raw_data
        result1.raw_data.update(result2.raw_data)
        
        # Update confidence
        all_confidences = []
        if result1.emails:
            all_confidences.extend([e.confidence for e in result1.emails])
        if result1.social_profiles:
            all_confidences.extend([s.confidence for s in result1.social_profiles])
        
        if all_confidences:
            result1.confidence = sum(all_confidences) / len(all_confidences)
        
        return result1
    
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
