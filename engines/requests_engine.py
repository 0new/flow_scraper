import asyncio
import logging
from typing import Optional, Dict, Any
import httpx
from bs4 import BeautifulSoup

from .base_engine import BaseEngine

logger = logging.getLogger(__name__)


class RequestsEngine(BaseEngine):
    """
    Simple HTTP client wrapper using httpx.
    Best for simple pages without JavaScript.
    Fast and lightweight.
    """
    
    name = "requests"
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.client: Optional[httpx.AsyncClient] = None
    
    async def _ensure_client(self):
        """Initialize HTTP client on first use"""
        if not self.client:
            self.client = httpx.AsyncClient(
                timeout=self.timeout,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Connection': 'keep-alive',
                },
                follow_redirects=True,
            )
    
    async def fetch(self, url: str, method: str = "GET", **options) -> str:
        """
        Fetch page using HTTP request.
        
        Args:
            url: URL to fetch
            method: HTTP method (GET, POST)
            **options: Additional request options (headers, data, etc.)
            
        Returns:
            HTML content of page
        """
        try:
            await self._ensure_client()
            
            if method.upper() == "POST":
                response = await self.client.post(url, **options)
            else:
                response = await self.client.get(url, **options)
            
            response.raise_for_status()
            
            return response.text
        
        except httpx.TimeoutException:
            logger.warning(f"Request timeout for {url}")
            raise asyncio.TimeoutError(f"Timeout fetching {url}")
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code} for {url}")
            raise
        except Exception as e:
            logger.error(f"Request error for {url}: {e}")
            raise
    
    async def fetch_json(self, url: str, **options) -> Dict:
        """Fetch JSON from URL"""
        try:
            await self._ensure_client()
            
            response = await self.client.get(url, **options)
            response.raise_for_status()
            
            return response.json()
        
        except Exception as e:
            logger.error(f"Error fetching JSON from {url}: {e}")
            return {}
    
    def parse(self, html: str, selector: str = None) -> list:
        """
        Parse HTML using BeautifulSoup.
        
        Args:
            html: HTML content
            selector: CSS selector to filter elements
            
        Returns:
            List of matching elements
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            if selector:
                return soup.select(selector)
            
            return [soup]
        
        except Exception as e:
            logger.error(f"Error parsing HTML: {e}")
            return []
    
    async def fetch_with_retry(
        self,
        url: str,
        max_retries: int = 3,
        backoff: float = 1.0
    ) -> str:
        """
        Fetch with retry logic and exponential backoff.
        
        Args:
            url: URL to fetch
            max_retries: Maximum number of retry attempts
            backoff: Initial backoff time in seconds
            
        Returns:
            HTML content
        """
        for attempt in range(max_retries):
            try:
                return await self.fetch(url)
            
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                
                wait_time = backoff * (2 ** attempt)
                logger.warning(f"Retry {attempt + 1}/{max_retries} for {url} after {wait_time}s")
                await asyncio.sleep(wait_time)
        
        raise Exception(f"Failed to fetch {url} after {max_retries} attempts")
    
    async def close(self):
        """Cleanup HTTP client"""
        if self.client:
            try:
                await self.client.aclose()
                self.client = None
            except Exception as e:
                logger.error(f"Error closing requests engine: {e}")

