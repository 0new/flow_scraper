"""
Search engine abstraction layer.

Provides individual searcher implementations for different search engines.
Each searcher can be used independently or combined via MultiSearcher.
"""

import asyncio
import logging
import os
from abc import ABC, abstractmethod
from typing import List, Optional, Dict
import httpx
from ..models import EnrichmentResult

logger = logging.getLogger(__name__)


class BaseSearcher(ABC):
    """
    Abstract base class for search engines.

    Searchers are independent, composable search implementations.
    Each searcher handles a specific search engine or strategy.
    """

    name: str = "base_searcher"

    @abstractmethod
    async def search(self, query: str, max_results: int = 10, result: Optional[EnrichmentResult] = None) -> EnrichmentResult:
        """
        Execute search and return EnrichmentResult with URLs in raw_data.

        Args:
            query: Search query string
            max_results: Maximum number of results to return
            result: Optional EnrichmentResult to add search data to

        Returns:
            EnrichmentResult with search results in raw_data['search_results']
        """
        pass

    def is_available(self) -> bool:
        """
        Check if this searcher is available (e.g., API keys configured).

        Returns:
            True if searcher can be used
        """
        return True


class GoogleSearcher(BaseSearcher):
    """
    Google search implementation.

    Uses Google Custom Search API if available, falls back to scraping.

    Environment Variables:
        GOOGLE_API_KEY: Google Custom Search API key
        GOOGLE_CSE_ID: Google Custom Search Engine ID
    """

    name = "google"

    def __init__(self, api_key: str = None, cse_id: str = None):
        """
        Initialize Google searcher.

        Args:
            api_key: Google API key (optional, defaults to env var)
            cse_id: Custom Search Engine ID (optional, defaults to env var)
        """
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        self.cse_id = cse_id or os.getenv("GOOGLE_CSE_ID")

    def is_available(self) -> bool:
        """Check if Google API credentials are configured"""
        return bool(self.api_key and self.cse_id)

    async def search(self, query: str, max_results: int = 10, result: Optional[EnrichmentResult] = None) -> EnrichmentResult:
        """
        Search Google using official Custom Search API or scraping fallback.
        Always captures snippets when available from Google API.
        """
        if result is None:
            result = EnrichmentResult(source=f"searcher:{self.name}")
        
        urls = []
        snippets_data = []
        
        # Try official API first
        if self.api_key and self.cse_id:
            try:
                urls, snippets_data = await self._search_api(query, max_results)
            except Exception as e:
                logger.warning(
                    f"Google API search failed: {e}, falling back to scraping"
                )

        # Fallback to scraping
        if not urls:
            try:
                urls = await self._search_scraping(query, max_results)
            except Exception as e:
                logger.warning(f"Google search failed: {e}")
        
        # Add search results to result
        if urls:
            result.raw_data['search_results'] = urls
            result.raw_data['urls'] = urls  # Keep for backward compatibility
            
            # Add snippets data if available
            if snippets_data:
                result.raw_data['search_results_with_snippets'] = snippets_data
        
        return result

    async def _search_api(self, query: str, max_results: int) -> tuple[List[str], List[Dict[str, str]]]:
        """Search using Google Custom Search API, returns URLs and snippets data"""
        async with httpx.AsyncClient(timeout=15) as client:
            print("making request")
            params = {
                "key": self.api_key,
                "cx": self.cse_id,
                "q": query,
                "num": min(max_results, 10),  # API max is 10 per request
            }
            response = await client.get(
                "https://www.googleapis.com/customsearch/v1", params=params
            )

            if response.status_code == 200:
                data = response.json()
                urls = []
                snippets_data = []

                if "items" in data:
                    for item in data["items"]:
                        if "link" in item:
                            urls.append(item["link"])
                            
                            # Capture snippet if available
                            snippet = item.get("snippet", "")
                            snippets_data.append({
                                "url": item["link"],
                                "snippet": snippet
                            })

                logger.debug(f"Google API search found {len(urls)} results with {len(snippets_data)} snippets")
                return urls, snippets_data
            else:
                raise Exception(f"Google API error: {response.status_code}")

    async def _search_scraping(self, query: str, max_results: int) -> List[str]:
        """Fallback scraping method"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        async with httpx.AsyncClient(timeout=10) as client:
            params = {"q": query, "num": max_results}
            response = await client.get(
                "https://www.google.com/search", params=params, headers=headers
            )

        # Simple regex extraction
        urls = self._extract_urls_from_html(response.text)
        logger.debug(f"Google scraping found {len(urls)} results")
        return urls[:max_results]

    @staticmethod
    def _extract_urls_from_html(html: str) -> List[str]:
        """Extract URLs from Google search HTML"""
        import re

        # Very basic extraction - Google obfuscates heavily
        urls = re.findall(r'href="/url\?q=([^&]+)', html)
        urls = [url for url in urls if "http" in url]
        return urls


class BingSearcher(BaseSearcher):
    """
    Bing search implementation.

    Uses web scraping (more reliable than Google scraping).
    Could be extended to use Bing API if BING_API_KEY is available.
    """

    name = "bing"

    def __init__(self, api_key: str = None):
        """
        Initialize Bing searcher.

        Args:
            api_key: Bing API key (optional, currently unused)
        """
        self.api_key = api_key or os.getenv("BING_API_KEY")

    async def search(self, query: str, max_results: int = 10, result: Optional[EnrichmentResult] = None) -> EnrichmentResult:
        """
        Search Bing using web scraping.
        """
        if result is None:
            result = EnrichmentResult(source=f"searcher:{self.name}")
        
        urls = []
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

            async with httpx.AsyncClient(timeout=10) as client:
                params = {"q": query, "count": max_results}
                response = await client.get(
                    "https://www.bing.com/search", params=params, headers=headers
                )

            urls = self._extract_urls_from_html(response.text)
            logger.debug(f"Bing search found {len(urls)} results")
            urls = urls[:max_results]

        except Exception as e:
            logger.warning(f"Bing search failed: {e}")
        
        # Add search results to result
        if urls:
            result.raw_data['search_results'] = urls
            result.raw_data['urls'] = urls  # Keep for backward compatibility
        
        return result

    @staticmethod
    def _extract_urls_from_html(html: str) -> List[str]:
        """Extract URLs from Bing search HTML"""
        import re

        # Extract href attributes
        urls = re.findall(r'href="(https?://[^"]+)"', html)
        # Filter out Bing's own URLs
        urls = [url for url in urls if not url.startswith("https://r.bing.com")]
        return urls


class SerpAPISearcher(BaseSearcher):
    """
    SerpAPI search implementation.

    Uses SerpAPI service for reliable, official search results.

    Environment Variables:
        SERPAPI_KEY: SerpAPI key
    """

    name = "serpapi"

    def __init__(self, api_key: str = None):
        """
        Initialize SerpAPI searcher.

        Args:
            api_key: SerpAPI key (optional, defaults to env var)
        """
        self.api_key = api_key or os.getenv("SERPAPI_KEY")

    def is_available(self) -> bool:
        """Check if SerpAPI key is configured"""
        return bool(self.api_key)

    async def search(self, query: str, max_results: int = 10, result: Optional[EnrichmentResult] = None) -> EnrichmentResult:
        """
        Search using SerpAPI.
        """
        if result is None:
            result = EnrichmentResult(source=f"searcher:{self.name}")
        
        if not self.api_key:
            logger.debug("SerpAPI key not available, skipping")
            return result

        urls = []
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                params = {
                    "q": query,
                    "api_key": self.api_key,
                    "num": max_results,
                    "engine": "google",
                }
                response = await client.get("https://serpapi.com/search", params=params)

            data = response.json()

            if "organic_results" in data:
                for result_item in data["organic_results"][:max_results]:
                    if "link" in result_item:
                        urls.append(result_item["link"])

            logger.debug(f"SerpAPI search found {len(urls)} results")

        except Exception as e:
            logger.warning(f"SerpAPI search failed: {e}")
        
        # Add search results to result
        if urls:
            result.raw_data['search_results'] = urls
            result.raw_data['urls'] = urls  # Keep for backward compatibility
        
        return result


class MultiSearcher(BaseSearcher):
    """
    Multi-engine searcher.

    Runs multiple searchers in parallel, deduplicates and merges results.
    This is the default behavior that matches the original SearchUtils.multi_search.
    """

    name = "multi"

    def __init__(self, engines: List[str] = None, searchers: List[BaseSearcher] = None):
        """
        Initialize multi-searcher.

        Args:
            engines: List of engine names to use (e.g., ['google', 'bing'])
            searchers: List of searcher instances (alternative to engine names)
        """
        if searchers:
            self.searchers = searchers
        else:
            # Default engines
            if engines is None:
                engines = ["google", "bing"]

            # Create searcher instances
            self.searchers = []
            for engine in engines:
                if engine == "google":
                    self.searchers.append(GoogleSearcher())
                elif engine == "bing":
                    self.searchers.append(BingSearcher())
                elif engine == "serpapi":
                    self.searchers.append(SerpAPISearcher())

    async def search(self, query: str, max_results: int = 10, result: Optional[EnrichmentResult] = None) -> EnrichmentResult:
        """
        Search across multiple engines in parallel, deduplicate results.

        Args:
            query: Search query
            max_results: Results to fetch per engine
            result: Optional EnrichmentResult to add search data to

        Returns:
            EnrichmentResult with deduplicated URLs in raw_data
        """
        if result is None:
            result = EnrichmentResult(source=f"searcher:{self.name}")
        
        # Run searches in parallel
        tasks = [searcher.search(query, max_results, result) for searcher in self.searchers]

        try:
            search_results = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True), timeout=15
            )
        except asyncio.TimeoutError:
            logger.warning(f"Multi-search timeout for query: {query}")
            search_results = []

        # Flatten and deduplicate URLs from all results
        all_urls = []
        for search_result in search_results:
            if isinstance(search_result, EnrichmentResult):
                urls = search_result.raw_data.get('search_results', [])
                all_urls.extend(urls)

        # Remove duplicates while preserving order
        seen = set()
        deduped = []
        for url in all_urls:
            url_lower = url.lower()
            if url_lower not in seen:
                seen.add(url_lower)
                deduped.append(url)

        logger.debug(
            f"Multi-search found {len(deduped)} deduplicated URLs from {len(self.searchers)} engines"
        )
        
        # Add search results to result
        if deduped:
            result.raw_data['search_results'] = deduped
            result.raw_data['urls'] = deduped  # Keep for backward compatibility
        
        return result
