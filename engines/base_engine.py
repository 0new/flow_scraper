from abc import ABC, abstractmethod


class BaseEngine(ABC):
    """Optional base class for scraping engines"""
    
    name: str = "base_engine"
    
    @abstractmethod
    async def fetch(self, url: str, **options) -> str:
        """Fetch page content"""
        pass
    
    def parse(self, html: str, selector: str = None) -> list:
        """Parse HTML with optional selector"""
        return []
    
    async def close(self):
        """Cleanup resources"""
        pass
