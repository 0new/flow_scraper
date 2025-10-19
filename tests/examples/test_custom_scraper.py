#!/usr/bin/env python3
"""
Example: Testing a custom scraper with mocks using the new Flow architecture

This shows how to test scrapers without making real network calls,
useful for unit testing and rapid iteration. Now uses the new four-component
architecture with BaseScraper and Flow orchestration.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.test_utils import TestPerson, MockSearchUtils, MockEngine, run_scraper_test_async
from core.base_scraper import BaseScraper
from core.flow.flow import Flow
from core.registry import registry
from utils.helpers import EmailExtractor


class ExampleWebEmailScraper(BaseScraper):
    """
    Example web scraper that extracts emails from a list of URLs.
    This is a simple scraper that only handles extraction - the Flow
    handles the search logic.
    """
    
    name = "example_web_email"
    description = "Extracts emails from a list of URLs"
    type = "search_based"
    
    async def _scrape(self, person, raw_data):
        """Extract emails from URLs provided in raw_data"""
        urls = raw_data.get('urls', [])
        if not urls:
            return self.create_result()
        
        # Crawl the URLs provided by the flow's search step
        from engines.requests_engine import RequestsEngine
        engine = RequestsEngine()
        html_data = {}
        
        for url in urls[:5]:  # Limit crawls
            try:
                html_data[url] = await engine.fetch(url)
            except Exception:
                pass  # Ignore failed crawls
        
        await engine.close()
        
        # Extract emails from HTML
        all_emails = []
        for url, html in html_data.items():
            emails = EmailExtractor.extract_emails(html)
            all_emails.extend(emails)
        
        # Deduplicate
        all_emails = list(set(all_emails))
        
        # Create results
        email_results = []
        for email in all_emails[:5]:  # Top 5
            email_results.append(
                self.create_email_result(
                    email=email,
                    source=self.name,
                    confidence=70.0
                )
            )
        
        confidence = 70.0 if email_results else 0.0
        
        return self.create_result(
            emails=email_results,
            confidence=confidence
        )


async def test_with_mocks():
    """Test scraper with mocked search and crawl using Flow architecture"""
    print("\n" + "="*60)
    print("TEST: Custom Scraper with Mocks (New Flow Architecture)")
    print("="*60)
    
    # Create test person
    person = TestPerson.create(
        name="John Doe",
        company="Acme Corp"
    )
    
    # Register the scraper
    scraper = ExampleWebEmailScraper()
    registry.register_scraper("example_web_email", scraper)
    
    # Create a Flow that replicates the old behavior
    web_email_flow = (Flow("web-email-flow")
        .search_with("multi", query_template='"{name}" "{company}" email')
        .scrape_with(["example_web_email"])
    )
    
    # Mock search results
    mock_search = MockSearchUtils({
        '"John Doe" "Acme Corp" email': [
            'https://acme.com/about',
            'https://acme.com/team'
        ],
        'John Doe Acme Corp contact': [
            'https://acme.com/contact'
        ]
    })
    
    # Mock HTML responses
    mock_engine = MockEngine({
        'https://acme.com/about': '''
            <html>
            <body>
                <h1>About Us</h1>
                <p>Contact John Doe at john.doe@acme.com</p>
                <p>Or reach our team at team@acme.com</p>
            </body>
            </html>
        ''',
        'https://acme.com/team': '''
            <html>
            <body>
                <h1>Our Team</h1>
                <div class="member">
                    <h2>John Doe</h2>
                    <p>Email: jdoe@acme.com</p>
                </div>
            </body>
            </html>
        ''',
        'https://acme.com/contact': '''
            <html>
            <body>
                <h1>Contact</h1>
                <p>General inquiries: info@acme.com</p>
            </body>
            </html>
        '''
    })
    
    # Mock the searcher in the flow
    from core.flow.searchers import MultiSearcher
    original_search = MultiSearcher.search
    
    # Track queries made
    queries_made = []
    
    async def mock_search_method(self, query, max_results=10):
        queries_made.append(query)
        results = await mock_search.multi_search(query)
        return results[:max_results]
    
    MultiSearcher.search = mock_search_method
    
    # Mock the scraper's crawl method
    original_scrape = scraper._scrape
    
    async def mock_scrape(person, context):
        urls = context.get('urls', [])
        if not urls:
            return scraper.create_result()
        
        # Use mock engine for crawling
        html_data = {}
        for url in urls[:5]:
            try:
                html_data[url] = await mock_engine.fetch(url)
            except Exception:
                pass
        
        # Extract emails from HTML
        all_emails = []
        for url, html in html_data.items():
            emails = EmailExtractor.extract_emails(html)
            all_emails.extend(emails)
        
        # Deduplicate
        all_emails = list(set(all_emails))
        
        # Create results
        email_results = []
        for email in all_emails[:5]:
            email_results.append(
                scraper.create_email_result(
                    email=email,
                    source=scraper.name,
                    confidence=70.0
                )
            )
        
        confidence = 70.0 if email_results else 0.0
        
        return scraper.create_result(
            emails=email_results,
            confidence=confidence
        )
    
    scraper._scrape = mock_scrape
    
    # Run test using Flow
    result = await web_email_flow.execute(person)
    
    # Verify results
    print(f"\n📊 Results:")
    print(f"  Emails found: {len(result.emails)}")
    print(f"  Confidence: {result.confidence:.1f}%")
    print(f"  Search queries made: {len(queries_made)}")
    print(f"  URLs crawled: {len(mock_engine.fetched_urls)}")
    
    if result.emails:
        print(f"\n✉️  Emails:")
        for email in result.emails:
            print(f"  - {email.email} ({email.confidence:.0f}%)")
    
    # Assertions
    assert len(result.emails) > 0, "Should find emails from mocked HTML"
    assert 'john.doe@acme.com' in [e.email for e in result.emails], "Should find john.doe@acme.com"
    assert len(queries_made) == 1, "Should make 1 search query"
    
    print(f"\n✅ All assertions passed!")
    
    # Restore original methods
    MultiSearcher.search = original_search
    scraper._scrape = original_scrape


async def test_without_mocks():
    """Test scraper with real network calls (for comparison)"""
    print("\n" + "="*60)
    print("TEST: Custom Scraper WITHOUT Mocks (Real Network)")
    print("="*60)
    print("⚠️  This will make real network calls")
    print("=" * 60)
    
    person = TestPerson.create(
        name="John Doe",
        company="Example Corp"
    )
    
    # Register the scraper
    scraper = ExampleWebEmailScraper()
    registry.register_scraper("example_web_email", scraper)
    
    # Create a Flow that replicates the old behavior
    web_email_flow = (Flow("web-email-flow")
        .search_with("multi", query_template='"{name}" "{company}" email')
        .scrape_with(["example_web_email"])
    )
    
    # Run without mocks
    result = await web_email_flow.execute(person)
    
    print(f"\nNote: Results depend on real search engines and may vary")


async def test_quality_metrics():
    """Test and report quality metrics using Flow architecture"""
    print("\n" + "="*60)
    print("TEST: Quality Metrics (New Flow Architecture)")
    print("="*60)
    
    person = TestPerson.tech_founder()
    
    # Register the scraper
    scraper = ExampleWebEmailScraper()
    registry.register_scraper("example_web_email", scraper)
    
    # Create a Flow
    web_email_flow = (Flow("web-email-flow")
        .search_with("multi", query_template='"{name}" "{company}" email')
        .scrape_with(["example_web_email"])
    )
    
    # Mock with varying quality results
    mock_search = MockSearchUtils({
        '"Jane Smith" "StartupCo" email': ['https://example.com/good'],
        'Jane Smith StartupCo contact': ['https://example.com/bad']
    })
    
    mock_engine = MockEngine({
        'https://example.com/good': 'Contact Jane Smith at jane@startupco.com',
        'https://example.com/bad': 'No relevant content here'
    })
    
    # Mock the searcher in the flow
    from core.flow.searchers import MultiSearcher
    original_search = MultiSearcher.search
    
    async def mock_search_method(self, query, max_results=10):
        results = await mock_search.multi_search(query)
        return results[:max_results]
    
    MultiSearcher.search = mock_search_method
    
    # Mock the scraper's crawl method
    original_scrape = scraper._scrape
    
    async def mock_scrape(person, context):
        urls = context.get('urls', [])
        if not urls:
            return scraper.create_result()
        
        # Use mock engine for crawling
        html_data = {}
        for url in urls[:5]:
            try:
                html_data[url] = await mock_engine.fetch(url)
            except Exception:
                pass
        
        # Extract emails from HTML
        all_emails = []
        for url, html in html_data.items():
            emails = EmailExtractor.extract_emails(html)
            all_emails.extend(emails)
        
        # Deduplicate
        all_emails = list(set(all_emails))
        
        # Create results
        email_results = []
        for email in all_emails[:5]:
            email_results.append(
                scraper.create_email_result(
                    email=email,
                    source=scraper.name,
                    confidence=70.0
                )
            )
        
        confidence = 70.0 if email_results else 0.0
        
        return scraper.create_result(
            emails=email_results,
            confidence=confidence
        )
    
    scraper._scrape = mock_scrape
    
    # Run using Flow
    result = await web_email_flow.execute(person)
    
    # Calculate metrics
    print(f"\n📈 Quality Metrics:")
    print(f"  Success: {result.is_successful()}")
    print(f"  Confidence: {result.confidence:.1f}%")
    print(f"  Execution Time: {result.execution_time:.2f}s")
    print(f"  Emails Found: {len(result.emails)}")
    
    if result.emails:
        avg_conf = sum(e.confidence for e in result.emails) / len(result.emails)
        print(f"  Avg Email Confidence: {avg_conf:.1f}%")
        
        # Quality assessment
        if avg_conf >= 80:
            print(f"  ✅ EXCELLENT quality")
        elif avg_conf >= 60:
            print(f"  ✓ GOOD quality")
        else:
            print(f"  ⚠️  FAIR quality")
    
    # Restore original methods
    MultiSearcher.search = original_search
    scraper._scrape = original_scrape


async def main():
    """Run all tests"""
    print("\n" + "🧪 " + "="*58)
    print("TESTING CUSTOM SCRAPER WITH NEW FLOW ARCHITECTURE")
    print("="*60)
    
    await test_with_mocks()
    await test_quality_metrics()
    
    # Uncomment to test with real network calls
    # await test_without_mocks()
    
    print("\n" + "="*60)
    print("✅ All tests completed")
    print("="*60)
    print("\nKey Takeaways:")
    print("  1. New Flow architecture separates search and scrape logic")
    print("  2. Scrapers are simpler - they only handle extraction")
    print("  3. Flow orchestrates search → scrape workflow")
    print("  4. Mocks let you test without network calls")
    print("  5. You can verify exact behavior with assertions")
    print("  6. Fast iteration - no waiting for real scrapers")
    print("  7. Test edge cases easily with controlled data")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

