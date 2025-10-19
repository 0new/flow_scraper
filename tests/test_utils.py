"""
Test utilities for rapid scraper/search quality testing.

Provides factories, mocks, and test runners to test individual scrapers
without running the full orchestrator.
"""

import asyncio
from typing import Dict, List, Optional, Any
from core.models import Person, EnrichmentResult, EmailResult, SocialProfileResult


class TestPerson:
    """Quick person factories for common test scenarios"""
    
    @staticmethod
    def create(
        name: str = "John Doe",
        company: str = "Acme Corp",
        title: str = "Software Engineer",
        linkedin_url: str = "https://linkedin.com/in/test",
        location: str = None,
        **kwargs
    ) -> Person:
        """Create a test person with common defaults"""
        return Person(
            linkedin_url=linkedin_url,
            name=name,
            company=company,
            title=title,
            location=location,
            **kwargs
        )
    
    @staticmethod
    def tech_founder() -> Person:
        """Tech startup founder persona"""
        return TestPerson.create(
            name="Jane Smith",
            company="StartupCo",
            title="Founder & CEO",
            linkedin_url="https://linkedin.com/in/janesmith"
        )
    
    @staticmethod
    def enterprise_exec() -> Person:
        """Enterprise executive persona"""
        return TestPerson.create(
            name="Bob Johnson",
            company="BigCorp Inc",
            title="VP of Sales",
            linkedin_url="https://linkedin.com/in/bobjohnson"
        )
    
    @staticmethod
    def engineer() -> Person:
        """Software engineer persona"""
        return TestPerson.create(
            name="Alice Chen",
            company="TechGiant",
            title="Senior Software Engineer",
            linkedin_url="https://linkedin.com/in/alicechen"
        )
    
    @staticmethod
    def minimal() -> Person:
        """Minimal person with just LinkedIn URL"""
        return Person(
            linkedin_url="https://linkedin.com/in/minimal",
            name=None,
            company=None,
            title=None
        )


class MockSearchUtils:
    """
    Mock search utility for testing without real network calls.
    
    Usage:
        mock_search = MockSearchUtils({
            "John Doe Acme Corp email": ["https://example.com/about"]
        })
        # Replace real search in your scraper
    """
    
    def __init__(self, mock_results: Dict[str, List[str]] = None):
        """
        Args:
            mock_results: Dict mapping query strings to lists of URLs
        """
        self.mock_results = mock_results or {}
        self.queries_made: List[str] = []
    
    async def multi_search(
        self,
        query: str,
        engines: List[str] = None,
        max_results_per_engine: int = 10,
        timeout: int = 15
    ) -> List[str]:
        """Mock implementation of SearchUtils.multi_search"""
        self.queries_made.append(query)
        return self.mock_results.get(query, [])
    
    async def google_search(self, query: str, max_results: int = 10) -> List[str]:
        """Mock Google search"""
        return self.mock_results.get(query, [])[:max_results]
    
    async def bing_search(self, query: str, max_results: int = 10) -> List[str]:
        """Mock Bing search"""
        return self.mock_results.get(query, [])[:max_results]


class MockEngine:
    """
    Mock scraping engine for testing without real HTTP requests.
    
    Usage:
        mock_engine = MockEngine({
            "https://example.com": "<html>Contact: test@example.com</html>"
        })
    """
    
    def __init__(self, mock_responses: Dict[str, str] = None):
        """
        Args:
            mock_responses: Dict mapping URLs to HTML content
        """
        self.mock_responses = mock_responses or {}
        self.fetched_urls: List[str] = []
    
    async def fetch(self, url: str, **kwargs) -> str:
        """Mock fetch implementation"""
        self.fetched_urls.append(url)
        return self.mock_responses.get(url, "<html></html>")
    
    async def fetch_json(self, url: str, **kwargs) -> Dict:
        """Mock JSON fetch"""
        self.fetched_urls.append(url)
        return {}
    
    async def close(self):
        """Mock cleanup"""
        pass


class TestResultBuilder:
    """Helper to build test results easily"""
    
    @staticmethod
    def create_email(
        email: str = "test@example.com",
        confidence: float = 75.0,
        source: str = "test",
        verified: bool = False
    ) -> EmailResult:
        """Create a test email result"""
        return EmailResult(
            email=email,
            source=source,
            confidence=confidence,
            verified=verified,
            is_catch_all=False,
            metadata={}
        )
    
    @staticmethod
    def create_social_profile(
        platform: str = "twitter",
        handle: str = "testuser",
        confidence: float = 75.0,
        source: str = "test"
    ) -> SocialProfileResult:
        """Create a test social profile result"""
        return SocialProfileResult(
            platform=platform,
            handle=handle,
            source=source,
            confidence=confidence,
            url=f"https://{platform}.com/{handle}",
            name="Test User",
            bio="Test bio",
            metadata={}
        )


def run_scraper_test(scraper, person: Person = None, verbose: bool = True) -> EnrichmentResult:
    """
    Quick test runner for any scraper.
    
    Args:
        scraper: The scraper instance to test
        person: Person to test with (default: TestPerson.create())
        verbose: Print detailed results
        
    Returns:
        EnrichmentResult from the scraper
        
    Usage:
        from tests.test_utils import run_scraper_test, TestPerson
        from providers.scrapers.github import GitHubProvider
        
        scraper = GitHubProvider()
        result = run_scraper_test(scraper, TestPerson.tech_founder())
    """
    
    async def _test():
        test_person = person or TestPerson.create()
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"SCRAPER: {scraper.name}")
            print(f"{'='*60}")
            print(f"Person: {test_person.name} @ {test_person.company}")
            print(f"Title: {test_person.title}")
            print(f"LinkedIn: {test_person.linkedin_url}")
            print("-" * 60)
        
        # Run scraper
        result = await scraper.scrape(test_person)
        
        if verbose:
            print(f"\n📊 RESULTS:")
            print(f"  Emails Found: {len(result.emails)}")
            print(f"  Social Profiles Found: {len(result.social_profiles)}")
            print(f"  Websites Found: {len(result.websites)}")
            print(f"  Confidence: {result.confidence:.1f}%")
            print(f"  Execution Time: {result.execution_time:.2f}s")
            print(f"  Error: {result.error or 'None'}")
            
            if result.emails:
                print(f"\n✉️  EMAILS:")
                for email in result.emails:
                    verified_marker = "✓" if email.verified else " "
                    print(f"  [{verified_marker}] {email.email}")
                    print(f"      Confidence: {email.confidence:.0f}% | Source: {email.source}")
                    if email.is_catch_all:
                        print(f"      ⚠️  Catch-all domain detected")
            
            if result.social_profiles:
                print(f"\n🐦 SOCIAL PROFILES:")
                for profile in result.social_profiles:
                    print(f"  @{profile.handle} ({profile.platform})")
                    print(f"      Confidence: {profile.confidence:.0f}% | Source: {profile.source}")
                    if profile.bio:
                        print(f"      Bio: {profile.bio[:80]}...")
            
            if result.websites:
                print(f"\n🌐 WEBSITES:")
                for website in result.websites:
                    print(f"  - {website}")
            
            if result.raw_data:
                print(f"\n🔍 RAW DATA:")
                for key, value in result.raw_data.items():
                    print(f"  {key}: {value}")
            
            print(f"\n{'='*60}\n")
        
        return result
    
    return asyncio.run(_test())


async def run_scraper_test_async(scraper, person: Person = None, verbose: bool = True) -> EnrichmentResult:
    """
    Async version of run_scraper_test for use in async contexts.
    
    Usage:
        result = await run_scraper_test_async(scraper, person)
    """
    test_person = person or TestPerson.create()
    
    if verbose:
        print(f"\n{'='*60}")
        print(f"SCRAPER: {scraper.name}")
        print(f"{'='*60}")
        print(f"Person: {test_person.name} @ {test_person.company}")
    
    result = await scraper.scrape(test_person)
    
    if verbose:
        print(f"\n📊 Results: {len(result.emails)} emails, {len(result.social_profiles)} social profiles")
        print(f"Confidence: {result.confidence:.1f}% | Time: {result.execution_time:.2f}s")
    
    return result


def compare_scrapers(scrapers: List[Any], person: Person = None) -> Dict[str, EnrichmentResult]:
    """
    Compare multiple scrapers on the same person.
    
    Args:
        scrapers: List of scraper instances
        person: Person to test with
        
    Returns:
        Dict mapping scraper name to result
        
    Usage:
        from providers.scrapers.github import GitHubProvider
        from providers.scrapers.harvester import HarvesterProvider
        
        results = compare_scrapers([
            GitHubProvider(),
            HarvesterProvider()
        ])
    """
    
    async def _compare():
        test_person = person or TestPerson.create()
        results = {}
        
        print(f"\n{'='*60}")
        print(f"COMPARING SCRAPERS")
        print(f"{'='*60}")
        print(f"Person: {test_person.name} @ {test_person.company}")
        print("-" * 60)
        
        for scraper in scrapers:
            print(f"\nTesting: {scraper.name}...")
            result = await scraper.scrape(test_person)
            results[scraper.name] = result
            print(f"  Emails: {len(result.emails)} | Social Profiles: {len(result.social_profiles)} | "
                  f"Confidence: {result.confidence:.1f}% | Time: {result.execution_time:.2f}s")
        
        print(f"\n{'='*60}")
        print("COMPARISON SUMMARY")
        print(f"{'='*60}")
        
        # Sort by confidence
        sorted_results = sorted(
            results.items(),
            key=lambda x: x[1].confidence,
            reverse=True
        )
        
        for name, result in sorted_results:
            print(f"\n{name}:")
            print(f"  Confidence: {result.confidence:.1f}%")
            print(f"  Emails: {len(result.emails)}")
            print(f"  Social Profiles: {len(result.social_profiles)}")
            print(f"  Time: {result.execution_time:.2f}s")
            print(f"  Error: {result.error or 'None'}")
        
        return results
    
    return asyncio.run(_compare())

