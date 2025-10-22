"""
Custom Google Search implementation using curl_cffi for anti-detection.

This searcher uses curl_cffi with browser impersonation to bypass Google's
bot detection and scrape search results with high success rates.
"""

import asyncio
import json
import logging
import os
from typing import Optional, Dict, Any
from urllib.parse import urlparse, parse_qs

from curl_cffi.requests import AsyncSession
from bs4 import BeautifulSoup

from .searchers import BaseSearcher
from ..models import EnrichmentResult

logger = logging.getLogger(__name__)


class GoogleCustomSearcher(BaseSearcher):
    """
    Custom Google searcher with anti-detection using curl_cffi.
    
    Features:
    - Browser impersonation (default: Android)
    - Cookie persistence across searches
    - Low-tech Google HTML parsing (gbv=1)
    - No API required
    
    Usage:
        searcher = GoogleCustomSearcher()
        result = await searcher.search("your query here")
    """
    
    name = "google_custom"
    
    def __init__(
        self,
        user_agent_key: str = "android",
        cookie_file: str = "data/google_custom_cookies.json",
        debug: bool = False
    ):
        """
        Initialize custom Google searcher.
        
        Args:
            user_agent_key: Browser profile to use (chrome_win, psp, android, ads_bot)
            cookie_file: Path to cookie persistence file
            debug: If True, save HTML responses for debugging
        """
        self.user_agent_key = user_agent_key
        self.cookie_file = cookie_file
        self.debug = debug
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(cookie_file), exist_ok=True)
    
    def _get_browser_profile(self, key: str = "android") -> Dict[str, Any]:
        """
        Get browser profile with user-agent, headers, and impersonate settings.
        
        Args:
            key: Profile key (chrome_win, psp, android, ads_bot)
            
        Returns:
            Dictionary with user_agent, impersonate, and headers
        """
        profiles = {
            "chrome_win": {
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                "impersonate": "chrome125",
                "headers": {
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Sec-CH-UA": '"Google Chrome";v="125", "Not.A/Brand";v="24", "Chromium";v="125"',
                    "Sec-CH-UA-Mobile": "?0",
                    "Sec-CH-UA-Platform": '"Windows"',
                },
            },
            "psp": {
                "user_agent": "Mozilla/4.0 (PSP (PlayStation Portable); 2.00)",
                "impersonate": "chrome110",
                "headers": {"Accept-Language": "en-US,en;q=0.9"},
            },
            "android": {
                "user_agent": "Mozilla/5.0 (Linux; Android 11; sdk_gphone_x86 Build/RSR1.240422.006; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/83.0.4103.106 Mobile Safari/537.36 GSA/11.13.8.21.x86",
                "impersonate": "chrome110",
                "headers": {"Accept-Language": "en-US,en;q=0.9"},
            },
            "ads_bot": {
                "user_agent": "AdsBot-Google (+http://www.google.com/adsbot.html)",
                "impersonate": "chrome110",
                "headers": {},
            },
        }
        
        profile = profiles.get(key)
        if not profile:
            logger.warning(
                f"Unknown user agent key: '{key}'. Using 'android' as fallback."
            )
            profile = profiles["android"]
        
        # Add User-Agent to headers
        profile["headers"]["User-Agent"] = profile["user_agent"]
        return profile
    
    def _load_cookies(self, session: AsyncSession) -> int:
        """
        Load cookies from file into session.
        
        Args:
            session: AsyncSession to load cookies into
            
        Returns:
            Number of cookies loaded
        """
        if not os.path.exists(self.cookie_file):
            logger.debug(f"No cookie file found at {self.cookie_file}")
            return 0
        
        try:
            with open(self.cookie_file, "r") as f:
                cookies_list = json.load(f)
                session.cookies.update({c["name"]: c["value"] for c in cookies_list})
                logger.debug(f"Loaded {len(cookies_list)} cookies from {self.cookie_file}")
                return len(cookies_list)
        except Exception as e:
            logger.warning(f"Could not load cookies from {self.cookie_file}: {e}")
            return 0
    
    def _save_cookies(self, session: AsyncSession) -> int:
        """
        Save session cookies to file.
        
        Args:
            session: AsyncSession with cookies to save
            
        Returns:
            Number of cookies saved
        """
        try:
            cookies_to_save = [
                {"name": name, "value": value}
                for name, value in session.cookies.items()
            ]
            
            with open(self.cookie_file, "w") as f:
                json.dump(cookies_to_save, f, indent=2)
            
            logger.debug(f"Saved {len(cookies_to_save)} cookies to {self.cookie_file}")
            return len(cookies_to_save)
        except Exception as e:
            logger.warning(f"Could not save cookies to {self.cookie_file}: {e}")
            return 0
    
    def _parse_google_html(self, html_content: str, max_results: int = 10) -> list:
        """
        Parse Google search results HTML.
        
        Args:
            html_content: HTML response from Google
            max_results: Maximum number of results to return
            
        Returns:
            List of dicts with rank, title, link, snippet
        """
        soup = BeautifulSoup(html_content, "lxml")
        
        # Target the main container for each search result in low-tech Google
        result_blocks = soup.select("div.Ww4FFb")
        
        logger.debug(f"Found {len(result_blocks)} result blocks in HTML")
        
        parsed_results = []
        
        for index, result in enumerate(result_blocks[:max_results]):
            title_element = result.select_one("div.ynAwRc")
            link_element = result.select_one("a.rTyHce")
            snippet_element = result.select_one("div.VwiC3b")
            
            # Skip if essential elements are missing
            if not (title_element and link_element):
                continue
            
            title = title_element.get_text(strip=True)
            raw_link = link_element.get("href")
            
            # Clean Google redirect URL to get actual destination
            clean_link = ""
            if raw_link and raw_link.startswith("/url?q="):
                parsed_url = urlparse(raw_link)
                query_params = parse_qs(parsed_url.query)
                clean_link = query_params.get("q", [None])[0]
            else:
                clean_link = raw_link
            
            snippet = (
                snippet_element.get_text(strip=True)
                if snippet_element
                else "No snippet available."
            )
            
            parsed_results.append({
                "rank": index + 1,
                "title": title,
                "link": clean_link,
                "snippet": snippet
            })
        
        return parsed_results
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        result: Optional[EnrichmentResult] = None
    ) -> EnrichmentResult:
        """
        Execute Google search with anti-detection.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            result: Optional EnrichmentResult to add search data to
            
        Returns:
            EnrichmentResult with search results in raw_data
        """
        if result is None:
            result = EnrichmentResult(source=f"searcher:{self.name}")
        
        # Get browser profile
        profile = self._get_browser_profile(self.user_agent_key)
        logger.info(f"Using '{self.user_agent_key}' browser profile for search")
        
        search_results = []
        
        try:
            async with AsyncSession(
                impersonate=profile["impersonate"],
                headers=profile["headers"]
            ) as session:
                # Load cookies
                cookies_loaded = self._load_cookies(session)
                
                # If no cookies, make initial request to Google homepage
                if cookies_loaded == 0:
                    logger.debug("No cookies found, visiting Google homepage first")
                    await session.get("https://www.google.com/")
                
                # Perform search with low-tech parameters
                search_url = f"https://www.google.com/search?q={query}&gbv=1&nfpr=1"
                logger.info(f"Searching Google: {query}")
                
                response = await session.get(search_url)
                
                logger.info(f"Search response status: {response.status_code}")
                
                if response.status_code == 200:
                    # Parse HTML
                    search_results = self._parse_google_html(response.text, max_results)
                    logger.info(f"Successfully parsed {len(search_results)} results")
                    
                    # Save cookies for next time
                    self._save_cookies(session)
                    
                    # Debug: save HTML if enabled
                    if self.debug:
                        debug_file = "google_custom_debug.html"
                        with open(debug_file, "w", encoding="utf-8") as f:
                            f.write(response.text)
                        logger.debug(f"Saved debug HTML to {debug_file}")
                else:
                    logger.error(
                        f"Search failed with status {response.status_code}"
                    )
                    result.error = f"HTTP {response.status_code}"
                    
                    # Save failed response for debugging
                    if self.debug:
                        with open("google_custom_failed.html", "w", encoding="utf-8") as f:
                            f.write(response.text)
        
        except Exception as e:
            logger.error(f"Error during Google custom search: {e}", exc_info=True)
            result.error = str(e)
        
        # Populate result in the format expected by Flow
        # Extract URLs from search results
        urls = [r['link'] for r in search_results if r.get('link')]
        
        # Convert detailed results to snippet format expected by validators
        snippets_data = [
            {
                'url': r['link'],
                'snippet': r['snippet'],
                'title': r.get('title', ''),
                'rank': r.get('rank', 0)
            }
            for r in search_results if r.get('link')
        ]
        
        # Store in expected format:
        # - search_results: list of URL strings
        # - search_results_with_snippets: list of dicts with url, snippet, etc.
        result.raw_data['search_results'] = urls
        result.raw_data['search_results_with_snippets'] = snippets_data
        result.raw_data['urls'] = urls  # Keep for backward compatibility
        
        return result
    
    def is_available(self) -> bool:
        """
        Check if searcher is available.
        
        Returns:
            Always True (no API keys required)
        """
        return True

