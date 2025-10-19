#!/usr/bin/env python3
"""
Example: Testing GitHub scraper in isolation

This shows how to test a single scraper without running the full orchestrator.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.test_utils import TestPerson, run_scraper_test_async
from providers.scrapers.github import GitHubProvider


async def test_github_basic():
    """Test GitHub scraper with basic tech person"""
    print("\n" + "="*60)
    print("TEST 1: Basic Tech Person")
    print("="*60)
    
    person = TestPerson.tech_founder()
    scraper = GitHubProvider()
    
    result = await run_scraper_test_async(scraper, person, verbose=True)
    
    # Assertions
    assert result is not None, "Should return a result"
    print(f"✓ Result returned")
    
    if result.error:
        print(f"⚠️  Error occurred: {result.error}")
    
    if result.emails:
        print(f"✓ Found {len(result.emails)} email(s)")
    else:
        print(f"⚠️  No emails found (may need GitHub token)")


async def test_github_custom_person():
    """Test with custom person data"""
    print("\n" + "="*60)
    print("TEST 2: Custom Person")
    print("="*60)
    
    # Create a real person to test (replace with actual data)
    person = TestPerson.create(
        name="Linus Torvalds",
        company="Linux Foundation",
        title="Creator of Linux"
    )
    
    scraper = GitHubProvider()
    result = await run_scraper_test_async(scraper, person, verbose=True)
    
    # Quality checks
    if result.emails:
        avg_confidence = sum(e.confidence for e in result.emails) / len(result.emails)
        print(f"\n📊 Average confidence: {avg_confidence:.1f}%")
        
        if avg_confidence >= 70:
            print("✓ Good quality results")
        else:
            print("⚠️  Lower quality results")


async def test_github_no_api_key():
    """Test behavior without API key"""
    print("\n" + "="*60)
    print("TEST 3: No API Key")
    print("="*60)
    
    person = TestPerson.engineer()
    scraper = GitHubProvider(api_token=None)
    
    # Check if scraper can handle
    can_handle = scraper.can_handle(person)
    print(f"Can handle without API key: {can_handle}")
    
    if not can_handle:
        print("✓ Correctly reports inability to handle without API key")


async def main():
    """Run all tests"""
    print("\n" + "🧪 " + "="*58)
    print("TESTING GITHUB SCRAPER QUALITY")
    print("="*60)
    
    await test_github_basic()
    await test_github_custom_person()
    await test_github_no_api_key()
    
    print("\n" + "="*60)
    print("✅ All tests completed")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

