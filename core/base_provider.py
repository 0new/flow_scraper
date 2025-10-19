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


class BaseSearchScraper(BaseProvider):
    """
    Optional base class for scrapers that follow search → crawl pattern.
    Provides built-in methods using SearchUtils for common searches.
    
    Subclasses can override:
    - generate_queries(person): Return list of search queries
    - extract(html, person): Extract data from crawled HTML
    - get_flow(): Return custom Flow for search strategy (NEW)
    
    Flow Support (NEW):
    Set default_searcher to customize search engine, or override get_flow() for full control.
    """
    
    # Default searcher to use (can override in subclasses)
    default_searcher: str = "multi"  # "google", "bing", "serpapi", "multi"
    
    async def _scrape(self, person: Person) -> EnrichmentResult:
        """
        Standard search → crawl → extract pattern.
        Don't override this - override generate_queries() and extract() instead.
        
        Can also override get_flow() to use custom search strategy.
        """
        try:
            # Check if custom flow is defined
            flow = self.get_flow()
            if flow:
                # Use flow-based execution
                return await flow.execute(person)
            
            # Fall back to traditional search → crawl → extract pattern
            # Generate search queries
            queries = self.generate_queries(person)
            if not queries:
                return self.create_result()
            
            # Search and get URLs
            urls = await self.search_all(queries)
            if not urls:
                return self.create_result()
            
            # Crawl URLs
            crawled_data = await self.crawl_all(urls)
            if not crawled_data:
                return self.create_result()
            
            # Extract structured data
            result = await self.extract(crawled_data, person)
            return result
            
        except Exception as e:
            return self.create_result(error=str(e))
    
    def get_flow(self):
        """
        Override to define custom search flow for this scraper.
        
        Returns:
            Flow instance or None to use default search behavior.
            
        Example:
            from core.flow import Flow
            return (Flow()
                .search_with("bing", query_template="{name} site:github.com")
                .scrape_with(["github"])
                .validate_with(min_confidence=0.8))
        """
        return None
    
    def generate_queries(self, person: Person) -> List[str]:
        """
        Override: Generate search queries for this person.
        
        Example:
            return [
                f'"{person.name}" "{person.company}" email',
                f'{person.name} {person.company} contact'
            ]
        """
        return []
    
    async def extract(self, html_data: dict, person: Person) -> EnrichmentResult:
        """
        Override: Extract structured data from crawled HTML.
        
        Args:
            html_data: Dict mapping URL → HTML content
            person: Person being enriched
            
        Returns:
            EnrichmentResult with extracted emails, twitter handles, etc.
        """
        return self.create_result()
    
    async def search_all(self, queries: List[str]) -> List[str]:
        """
        Search using configured searcher (respects default_searcher attribute).
        
        Returns:
            List of deduplicated URLs from all search engines
        """
        from ..core.flow.searchers import (
            GoogleSearcher, BingSearcher, SerpAPISearcher, MultiSearcher
        )
        
        # Create searcher based on default_searcher attribute
        if self.default_searcher == "google":
            searcher = GoogleSearcher()
        elif self.default_searcher == "bing":
            searcher = BingSearcher()
        elif self.default_searcher == "serpapi":
            searcher = SerpAPISearcher()
        else:  # "multi" or default
            searcher = MultiSearcher()
        
        urls = []
        for query in queries:
            query_urls = await searcher.search(query)
            urls.extend(query_urls)
        
        # Deduplicate while preserving order
        seen = set()
        deduped = []
        for url in urls:
            if url not in seen:
                seen.add(url)
                deduped.append(url)
        
        return deduped
    
    async def crawl_all(self, urls: List[str], max_urls: int = 10) -> dict:
        """
        Crawl URLs using Crawl4AI for structured extraction.
        
        Args:
            urls: List of URLs to crawl
            max_urls: Maximum URLs to crawl (limit resource usage)
            
        Returns:
            Dict mapping URL → HTML/extracted content
        """
        from ..engines.crawl4ai_engine import Crawl4AIEngine
        
        engine = Crawl4AIEngine()
        results = {}
        
        for url in urls[:max_urls]:
            try:
                content = await engine.fetch(url)
                results[url] = content
            except Exception as e:
                # Silently skip failed crawls
                pass
        
        return results
    
    async def test_search_quality(self, person: Person) -> dict:
        """
        Test search component - show queries and analyze URL quality.
        
        Returns:
            {
                'queries': [...],
                'urls': [...],
                'url_scores': [(url, relevance_score), ...],
                'analysis': {...}
            }
        """
        from ..utils.search import SearchUtils
        
        queries = self.generate_queries(person)
        urls = await self.search_all(queries)
        
        # Score URL relevance
        scored_urls = SearchUtils.score_urls(urls, person=person)
        
        return {
            'queries': queries,
            'urls': urls,
            'url_scores': scored_urls,
            'analysis': {
                'total_urls': len(urls),
                'avg_score': sum(s for _, s in scored_urls) / len(scored_urls) if scored_urls else 0,
                'high_quality': sum(1 for _, s in scored_urls if s > 50),
                'low_quality': sum(1 for _, s in scored_urls if s < 20),
            }
        }
    
    async def test_extraction(self, content, person: Person, is_url: bool = False) -> EnrichmentResult:
        """
        Test extraction component independently.
        
        Args:
            content: Either URL string (if is_url=True) or HTML string/dict (if is_url=False)
            person: Person to extract data for
            is_url: If True, fetch from URL first; if False, use content directly
        
        Returns:
            EnrichmentResult from extraction
        """
        if is_url:
            # Fetch HTML from URL
            html_data = await self.crawl_all([content], max_urls=1)
        else:
            # Use content directly
            if isinstance(content, str):
                html_data = {'test': content}
            else:
                html_data = content
        
        return await self.extract(html_data, person)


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
