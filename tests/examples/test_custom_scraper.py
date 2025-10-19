#!/usr/bin/env python3
"""
Example: Testing a custom scraper with mocks

This shows how to test scrapers without making real network calls,
useful for unit testing and rapid iteration.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.test_utils import TestPerson, MockSearchUtils, MockEngine, run_scraper_test_async
from core.base_provider import BaseSearchScraper
from utils.helpers import EmailExtractor


class ExampleCustomScraper(BaseSearchScraper):
    """
    Example custom scraper that searches for person profiles
    and extracts emails from the results.
    """
    
    name = "example_custom"
    description = "Example custom scraper"
    tier = 5
    data_types = ["email"]
    
    def generate_queries(self, person):
        """Generate search queries for this person"""
        queries = []
        
        if person.name and person.company:
            queries.append(f'"{person.name}" "{person.company}" email')
            queries.append(f'{person.name} {person.company} contact')
        
        return queries
    
    async def extract(self, html_data, person):
        """Extract emails from crawled HTML"""
        all_emails = []
        
        for url, html in html_data.items():
            # Extract emails from HTML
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
    """Test scraper with mocked search and crawl"""
    print("\n" + "="*60)
    print("TEST: Custom Scraper with Mocks")
    print("="*60)
    
    # Create test person
    person = TestPerson.create(
        name="John Doe",
        company="Acme Corp"
    )
    
    # Create scraper
    scraper = ExampleCustomScraper()
    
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
    
    # Replace scraper's search/crawl methods with mocks
    original_search = scraper.search_all
    original_crawl = scraper.crawl_all
    
    async def mock_search_all(queries):
        urls = []
        for query in queries:
            results = await mock_search.multi_search(query)
            urls.extend(results)
        return list(set(urls))
    
    async def mock_crawl_all(urls, max_urls=10):
        results = {}
        for url in urls[:max_urls]:
            html = await mock_engine.fetch(url)
            results[url] = html
        return results
    
    scraper.search_all = mock_search_all
    scraper.crawl_all = mock_crawl_all
    
    # Run test
    result = await scraper.scrape(person)
    
    # Verify results
    print(f"\n📊 Results:")
    print(f"  Emails found: {len(result.emails)}")
    print(f"  Confidence: {result.confidence:.1f}%")
    print(f"  Search queries made: {len(mock_search.queries_made)}")
    print(f"  URLs crawled: {len(mock_engine.fetched_urls)}")
    
    if result.emails:
        print(f"\n✉️  Emails:")
        for email in result.emails:
            print(f"  - {email.email} ({email.confidence:.0f}%)")
    
    # Assertions
    assert len(result.emails) > 0, "Should find emails from mocked HTML"
    assert 'john.doe@acme.com' in [e.email for e in result.emails], "Should find john.doe@acme.com"
    assert len(mock_search.queries_made) == 2, "Should make 2 search queries"
    
    print(f"\n✅ All assertions passed!")
    
    # Restore original methods
    scraper.search_all = original_search
    scraper.crawl_all = original_crawl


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
    
    scraper = ExampleCustomScraper()
    
    # Run without mocks
    result = await run_scraper_test_async(scraper, person, verbose=True)
    
    print(f"\nNote: Results depend on real search engines and may vary")


async def test_quality_metrics():
    """Test and report quality metrics"""
    print("\n" + "="*60)
    print("TEST: Quality Metrics")
    print("="*60)
    
    person = TestPerson.tech_founder()
    scraper = ExampleCustomScraper()
    
    # Mock with varying quality results
    mock_search = MockSearchUtils({
        '"Jane Smith" "StartupCo" email': ['https://example.com/good'],
        'Jane Smith StartupCo contact': ['https://example.com/bad']
    })
    
    mock_engine = MockEngine({
        'https://example.com/good': 'Contact Jane Smith at jane@startupco.com',
        'https://example.com/bad': 'No relevant content here'
    })
    
    # Replace methods
    async def mock_search_all(queries):
        urls = []
        for query in queries:
            results = await mock_search.multi_search(query)
            urls.extend(results)
        return list(set(urls))
    
    async def mock_crawl_all(urls, max_urls=10):
        results = {}
        for url in urls[:max_urls]:
            html = await mock_engine.fetch(url)
            results[url] = html
        return results
    
    scraper.search_all = mock_search_all
    scraper.crawl_all = mock_crawl_all
    
    # Run
    result = await scraper.scrape(person)
    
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


async def main():
    """Run all tests"""
    print("\n" + "🧪 " + "="*58)
    print("TESTING CUSTOM SCRAPER WITH MOCKS")
    print("="*60)
    
    await test_with_mocks()
    await test_quality_metrics()
    
    # Uncomment to test with real network calls
    # await test_without_mocks()
    
    print("\n" + "="*60)
    print("✅ All tests completed")
    print("="*60)
    print("\nKey Takeaways:")
    print("  1. Mocks let you test without network calls")
    print("  2. You can verify exact behavior with assertions")
    print("  3. Fast iteration - no waiting for real scrapers")
    print("  4. Test edge cases easily with controlled data")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

