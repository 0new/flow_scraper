import asyncio
import logging
from typing import Optional, Dict, Any
try:
    from crawl4ai import AsyncWebCrawler
    from crawl4ai.extraction_strategy import JsonCssExtractionStrategy
except ImportError:
    AsyncWebCrawler = None

from .base_engine import BaseEngine

logger = logging.getLogger(__name__)


class Crawl4AIEngine(BaseEngine):
    """
    Crawl4AI wrapper for structured data extraction.
    Excellent at finding structured content in pages.
    """
    
    name = "crawl4ai"
    
    def __init__(self):
        self.crawler = None
        self._initialized = False
    
    async def _ensure_initialized(self):
        """Initialize crawler on first use"""
        if not AsyncWebCrawler:
            raise ImportError("crawl4ai not installed. Install with: pip install crawl4ai")
        
        if not self._initialized:
            self.crawler = AsyncWebCrawler()
            await self.crawler.__aenter__()
            self._initialized = True
    
    async def fetch(self, url: str, extraction_strategy: str = None, **options) -> Dict[str, Any]:
        """
        Fetch page using Crawl4AI with optional extraction strategy.
        
        Args:
            url: URL to crawl
            extraction_strategy: 'json' or 'markdown' (default)
            **options: Additional crawl options
            
        Returns:
            Dict with 'content', 'html', 'markdown', and extracted data
        """
        try:
            await self._ensure_initialized()
            
            # Configure extraction strategy
            if extraction_strategy == 'json':
                # Extract structured JSON data
                strategy = JsonCssExtractionStrategy(
                    schema={
                        "type": "object",
                        "properties": {
                            "emails": {"type": "array", "items": {"type": "string"}},
                            "twitter": {"type": "array", "items": {"type": "string"}},  # Note: kept as 'twitter' for backwards compatibility with crawl4ai extraction
                            "links": {"type": "array", "items": {"type": "string"}},
                        }
                    }
                )
            else:
                strategy = None
            
            # Crawl with strategy
            result = await self.crawler.arun(
                url=url,
                extraction_strategy=strategy,
                wait_for_images=False,
                cache_mode="no_cache",
                **options
            )
            
            return {
                'html': result.html,
                'markdown': result.markdown,
                'extracted_content': result.extracted_content,
                'cleaned_html': result.cleaned_html,
                'url': result.url,
                'status_code': result.status_code,
            }
        
        except asyncio.TimeoutError:
            logger.warning(f"Crawl4AI timeout for {url}")
            raise
        except Exception as e:
            logger.error(f"Crawl4AI error for {url}: {e}")
            raise
    
    async def fetch_markdown(self, url: str) -> str:
        """Fetch page and return markdown content"""
        try:
            result = await self.fetch(url)
            return result.get('markdown', '')
        except Exception as e:
            logger.error(f"Error fetching markdown from {url}: {e}")
            return ""
    
    async def fetch_structured_data(self, url: str) -> Dict:
        """Fetch page and extract structured data"""
        try:
            result = await self.fetch(url, extraction_strategy='json')
            return result.get('extracted_content', {})
        except Exception as e:
            logger.error(f"Error extracting structured data from {url}: {e}")
            return {}
    
    def parse(self, html: str, selector: str = None) -> list:
        """Parse HTML (Crawl4AI does this automatically)"""
        # For Crawl4AI, parsing is handled during fetch
        return []
    
    async def close(self):
        """Cleanup"""
        if self.crawler and self._initialized:
            try:
                await self.crawler.__aexit__(None, None, None)
                self._initialized = False
            except Exception as e:
                logger.error(f"Error closing Crawl4AI: {e}")
