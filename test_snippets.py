#!/usr/bin/env python3
"""
Test script to check if Google searcher supports snippets functionality.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.flow.searchers import GoogleSearcher, SerpAPISearcher
from core.models import EnrichmentResult


async def test_google_searcher_snippets():
    """Test Google searcher with snippets support"""
    print("🔍 Testing Google Searcher with Snippets")
    print("=" * 50)
    
    # Check if API keys are configured
    api_key = os.getenv("GOOGLE_API_KEY")
    cse_id = os.getenv("GOOGLE_CSE_ID")
    
    print(f"Google API Key: {'✅ Configured' if api_key else '❌ Not configured'}")
    print(f"Google CSE ID: {'✅ Configured' if cse_id else '❌ Not configured'}")
    print()
    
    # Create Google searcher
    searcher = GoogleSearcher()
    
    if not searcher.is_available():
        print("❌ Google searcher not available (missing API credentials)")
        return
    
    # Test search
    query = "Python programming tutorials"
    print(f"Search Query: {query}")
    print()
    
    try:
        result = await searcher.search(query, max_results=5)
        
        print("📊 Search Results:")
        print(f"  Source: {result.source}")
        print(f"  Raw Data Keys: {list(result.raw_data.keys())}")
        
        if 'search_results' in result.raw_data:
            urls = result.raw_data['search_results']
            print(f"  URLs Found: {len(urls)}")
            for i, url in enumerate(urls, 1):
                print(f"    {i}. {url}")
        else:
            print("  No search results found")
        
        # Check if snippets are included
        print("\n🔍 Snippet Analysis:")
        if 'snippets' in result.raw_data:
            snippets = result.raw_data['snippets']
            print(f"  Snippets Found: {len(snippets)}")
            for i, snippet in enumerate(snippets, 1):
                print(f"    {i}. {snippet[:100]}...")
        else:
            print("  ❌ No snippets found in results")
            print("  Current implementation only returns URLs")
        
    except Exception as e:
        print(f"❌ Error during search: {e}")


async def test_serpapi_searcher_snippets():
    """Test SerpAPI searcher with snippets support"""
    print("\n🔍 Testing SerpAPI Searcher with Snippets")
    print("=" * 50)
    
    # Check if API key is configured
    api_key = os.getenv("SERPAPI_KEY")
    print(f"SerpAPI Key: {'✅ Configured' if api_key else '❌ Not configured'}")
    print()
    
    # Create SerpAPI searcher
    searcher = SerpAPISearcher()
    
    if not searcher.is_available():
        print("❌ SerpAPI searcher not available (missing API key)")
        return
    
    # Test search
    query = "Python programming tutorials"
    print(f"Search Query: {query}")
    print()
    
    try:
        result = await searcher.search(query, max_results=5)
        
        print("📊 Search Results:")
        print(f"  Source: {result.source}")
        print(f"  Raw Data Keys: {list(result.raw_data.keys())}")
        
        if 'search_results' in result.raw_data:
            urls = result.raw_data['search_results']
            print(f"  URLs Found: {len(urls)}")
            for i, url in enumerate(urls, 1):
                print(f"    {i}. {url}")
        else:
            print("  No search results found")
        
        # Check if snippets are included
        print("\n🔍 Snippet Analysis:")
        if 'snippets' in result.raw_data:
            snippets = result.raw_data['snippets']
            print(f"  Snippets Found: {len(snippets)}")
            for i, snippet in enumerate(snippets, 1):
                print(f"    {i}. {snippet[:100]}...")
        else:
            print("  ❌ No snippets found in results")
            print("  Current implementation only returns URLs")
        
    except Exception as e:
        print(f"❌ Error during search: {e}")


async def main():
    """Run all tests"""
    print("🧪 Testing Search Snippets Functionality")
    print("=" * 60)
    print()
    
    await test_google_searcher_snippets()
    await test_serpapi_searcher_snippets()
    
    print("\n" + "=" * 60)
    print("✅ Testing completed!")
    print("\n💡 Note: Current searchers only return URLs, not snippets.")
    print("   To add snippet support, we need to modify the searcher implementations.")


if __name__ == "__main__":
    asyncio.run(main())
