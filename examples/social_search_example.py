import asyncio
import re
from typing import Dict, Any, List, Optional, Tuple

# Core components from the repository
from core.models import Person, EnrichmentResult, SocialProfileResult
from core.flow.flow import Flow
from core.registry import registry
from core.base_scraper import BaseScraper
from engines.requests_engine import RequestsEngine


async def main():
    import asyncio
    from core.flow.searchers import GoogleSearcher

    searcher = GoogleSearcher()

    result = await searcher.search(
        query="Ayush singh Second brain labs x OR twitter OR instagram OR github"
    )
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
