import asyncio
import logging
from typing import Optional, Dict, Any, List
from playwright.async_api import async_playwright, Browser, Page, BrowserContext

from .base_engine import BaseEngine

logger = logging.getLogger(__name__)


class PlaywrightEngine(BaseEngine):
    """
    Playwright wrapper for browser automation.
    Best for JavaScript-heavy sites and human-like behavior.
    Includes stealth mode and anti-bot detection.
    """
    
    name = "playwright"
    
    def __init__(self, headless: bool = True, browser_type: str = "chromium"):
        self.headless = headless
        self.browser_type = browser_type
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self._initialized = False
    
    async def _ensure_initialized(self):
        """Initialize browser on first use"""
        if not self._initialized:
            self.playwright = await async_playwright().start()
            
            # Launch browser
            if self.browser_type == "firefox":
                self.browser = await self.playwright.firefox.launch(headless=self.headless)
            elif self.browser_type == "webkit":
                self.browser = await self.playwright.webkit.launch(headless=self.headless)
            else:
                self.browser = await self.playwright.chromium.launch(headless=self.headless)
            
            # Create context with stealth settings
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='en-US',
                timezone_id='America/New_York',
            )
            
            # Add stealth scripts
            await self.context.add_init_script("""
                // Overwrite navigator.webdriver
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                
                // Add plugins
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
                
                // Add languages
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });
            """)
            
            self._initialized = True
    
    async def fetch(
        self,
        url: str,
        wait_for_selector: str = None,
        wait_time: int = 0,
        **options
    ) -> str:
        """
        Fetch page using Playwright browser.
        
        Args:
            url: URL to fetch
            wait_for_selector: Optional CSS selector to wait for
            wait_time: Additional wait time in seconds
            **options: Additional page options
            
        Returns:
            HTML content of page
        """
        try:
            await self._ensure_initialized()
            
            page = await self.context.new_page()
            
            try:
                # Navigate to page
                await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                
                # Wait for selector if specified
                if wait_for_selector:
                    await page.wait_for_selector(wait_for_selector, timeout=10000)
                
                # Additional wait time
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                
                # Get HTML content
                html = await page.content()
                return html
            
            finally:
                await page.close()
        
        except asyncio.TimeoutError:
            logger.warning(f"Playwright timeout for {url}")
            raise
        except Exception as e:
            logger.error(f"Playwright error for {url}: {e}")
            raise
    
    async def fetch_with_interactions(
        self,
        url: str,
        actions: List[Dict[str, Any]] = None
    ) -> str:
        """
        Fetch page with custom interactions (clicks, scrolls, etc.)
        
        Args:
            url: URL to fetch
            actions: List of actions to perform
                     [{"type": "click", "selector": ".btn"}, 
                      {"type": "scroll", "amount": 500}]
        
        Returns:
            HTML content after interactions
        """
        try:
            await self._ensure_initialized()
            
            page = await self.context.new_page()
            
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                
                # Perform actions
                if actions:
                    for action in actions:
                        action_type = action.get('type')
                        
                        if action_type == 'click':
                            selector = action.get('selector')
                            await page.click(selector)
                            await asyncio.sleep(1)
                        
                        elif action_type == 'scroll':
                            amount = action.get('amount', 500)
                            await page.evaluate(f'window.scrollBy(0, {amount})')
                            await asyncio.sleep(0.5)
                        
                        elif action_type == 'wait':
                            wait_time = action.get('time', 1)
                            await asyncio.sleep(wait_time)
                        
                        elif action_type == 'type':
                            selector = action.get('selector')
                            text = action.get('text', '')
                            await page.type(selector, text)
                
                html = await page.content()
                return html
            
            finally:
                await page.close()
        
        except Exception as e:
            logger.error(f"Playwright interaction error for {url}: {e}")
            raise
    
    async def extract_links(self, url: str) -> List[str]:
        """Extract all links from page"""
        try:
            await self._ensure_initialized()
            
            page = await self.context.new_page()
            
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                
                # Extract all href attributes
                links = await page.evaluate('''
                    () => {
                        return Array.from(document.querySelectorAll('a[href]'))
                            .map(a => a.href);
                    }
                ''')
                
                return links
            
            finally:
                await page.close()
        
        except Exception as e:
            logger.error(f"Error extracting links from {url}: {e}")
            return []
    
    async def screenshot(self, url: str, output_path: str) -> bool:
        """Take screenshot of page"""
        try:
            await self._ensure_initialized()
            
            page = await self.context.new_page()
            
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                await page.screenshot(path=output_path, full_page=True)
                return True
            
            finally:
                await page.close()
        
        except Exception as e:
            logger.error(f"Error taking screenshot of {url}: {e}")
            return False
    
    async def close(self):
        """Cleanup browser resources"""
        if self._initialized:
            try:
                if self.context:
                    await self.context.close()
                if self.browser:
                    await self.browser.close()
                if self.playwright:
                    await self.playwright.stop()
                
                self._initialized = False
            
            except Exception as e:
                logger.error(f"Error closing Playwright: {e}")

