"""
Base Apify scraper for handling Apify Actor API boilerplate.

This provides a common base class for all Apify-based scrapers,
handling API authentication, rate limiting, and common patterns.
"""

import asyncio
import json
from typing import Dict, Any, List, Optional
from core.base_scraper import BaseScraper
from core.models import Person, EnrichmentResult


class ApifyActorScraper(BaseScraper):
    """
    Base class for Apify Actor scrapers.
    
    Handles common Apify API patterns:
    - Authentication
    - Rate limiting
    - Input/output formatting
    - Error handling
    """
    
    type = "apify"
    
    def __init__(self, actor_id: str, api_token: str = None, timeout: int = 300):
        """
        Initialize Apify scraper.
        
        Args:
            actor_id: Apify Actor ID
            api_token: Apify API token (if None, uses environment variable)
            timeout: Timeout in seconds
        """
        self.actor_id = actor_id
        self.api_token = api_token or self._get_api_token()
        self.timeout = timeout
        
        if not self.api_token:
            raise ValueError("Apify API token is required")
    
    def _get_api_token(self) -> Optional[str]:
        """Get API token from environment variable"""
        import os
        return os.getenv('APIFY_API_TOKEN')
    
    async def _scrape(self, person: Person, raw_data: Dict[str, Any]) -> EnrichmentResult:
        """Execute Apify Actor and return results"""
        try:
            # Prepare input for Apify Actor
            actor_input = self._prepare_actor_input(person, raw_data)
            
            # Run Actor
            result_data = await self._run_actor(actor_input)
            
            # Parse results
            return self._parse_actor_results(result_data, person)
            
        except Exception as e:
            return self.create_result(error=str(e))
    
    def _prepare_actor_input(self, person: Person, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare input for Apify Actor.
        
        Override in subclasses to customize input format.
        """
        return {
            "person": {
                "name": person.name,
                "company": person.company,
                "title": person.title,
                "location": person.location,
                "linkedin_url": person.linkedin_url
            },
            "context": context
        }
    
    async def _run_actor(self, actor_input: Dict[str, Any]) -> Dict[str, Any]:
        """Run Apify Actor and return results"""
        try:
            from apify_client import ApifyClient
            
            client = ApifyClient(self.api_token)
            
            # Run Actor
            run = client.actor(self.actor_id).call(
                run_input=actor_input,
                timeout_secs=self.timeout
            )
            
            # Get results
            results = []
            async for item in client.dataset(run["defaultDatasetId"]).iterate_items():
                results.append(item)
            
            return {
                "items": results,
                "run_info": run
            }
            
        except Exception as e:
            raise Exception(f"Apify Actor execution failed: {e}")
    
    def _parse_actor_results(self, result_data: Dict[str, Any], person: Person) -> EnrichmentResult:
        """
        Parse Apify Actor results into EnrichmentResult.
        
        Override in subclasses to customize parsing logic.
        """
        emails = []
        social_profiles = []
        websites = []
        
        for item in result_data.get("items", []):
            # Parse emails
            if "emails" in item:
                for email_data in item["emails"]:
                    email = self.create_email_result(
                        email=email_data.get("email", ""),
                        source=f"apify:{self.actor_id}",
                        confidence=email_data.get("confidence", 50.0),
                        verified=email_data.get("verified", False),
                        metadata=email_data.get("metadata", {})
                    )
                    emails.append(email)
            
            # Parse social profiles
            if "social_profiles" in item:
                for social_data in item["social_profiles"]:
                    social_profile = self.create_social_profile_result(
                        platform=social_data.get("platform", ""),
                        handle=social_data.get("handle", ""),
                        source=f"apify:{self.actor_id}",
                        confidence=social_data.get("confidence", 50.0),
                        url=social_data.get("url", ""),
                        name=social_data.get("name", ""),
                        bio=social_data.get("bio", ""),
                        metadata=social_data.get("metadata", {})
                    )
                    social_profiles.append(social_profile)
            
            # Parse websites
            if "websites" in item:
                websites.extend(item["websites"])
        
        # Calculate overall confidence
        all_confidences = []
        if emails:
            all_confidences.extend([e.confidence for e in emails])
        if social_profiles:
            all_confidences.extend([s.confidence for s in social_profiles])
        
        confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0
        
        return self.create_result(
            emails=emails,
            social_profiles=social_profiles,
            websites=websites,
            confidence=confidence,
            raw_data=result_data
        )
    
    def can_handle(self, person: Person) -> bool:
        """Check if this scraper can handle the person"""
        # Override in subclasses for specific logic
        return bool(person.name or person.linkedin_url)
