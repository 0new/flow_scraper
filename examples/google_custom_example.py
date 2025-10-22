"""
Example usage of GoogleCustomSearcher.

This demonstrates how to use the custom Google searcher both standalone
and within a Flow.
"""

import asyncio
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.flow.google_custom_searcher import GoogleCustomSearcher
from core.flow.flow import Flow
from core.models import Person


async def standalone_example():
    """Use GoogleCustomSearcher standalone without Flow."""
    print("=" * 60)
    print("STANDALONE USAGE EXAMPLE")
    print("=" * 60)
    
    # Create searcher instance
    searcher = GoogleCustomSearcher(
        user_agent_key="android",  # Default, can also use: chrome_win, psp, ads_bot
        debug=True  # Save HTML for debugging
    )
    
    # Perform search
    query = "shubham kumar sbl.co instagram OR x"
    print(f"\nSearching: {query}\n")
    
    result = await searcher.search(query, max_results=5)
    
    # Display results
    if result.error:
        print(f"Error: {result.error}")
    else:
        print(f"Found {len(result.raw_data.get('search_results', []))} results:\n")
        
        for item in result.raw_data.get('search_results', []):
            print(f"[{item['rank']}] {item['title']}")
            print(f"    URL: {item['link']}")
            print(f"    Snippet: {item['snippet'][:100]}...")
            print()


async def flow_example():
    """Use GoogleCustomSearcher within a Flow."""
    print("=" * 60)
    print("FLOW INTEGRATION EXAMPLE")
    print("=" * 60)
    
    # Create a flow with custom searcher
    custom_searcher = GoogleCustomSearcher()
    
    flow = (Flow("custom_google_flow")
        .search_with(
            custom_searcher,
            query_template='"{name}" "{company}" instagram OR x OR twitter',
            max_results=10
        ))
    
    # Create test person
    person = Person(
        name="Shubham Kumar",
        company="sbl.co",
        linkedin_url="https://linkedin.com/in/example"
    )
    
    print(f"\nSearching for: {person.name} at {person.company}\n")
    
    # Execute flow (just the search step, no scraping)
    result = await flow.execute(person)
    
    # Display results
    search_results = result.raw_data.get('search_results', [])
    print(f"Found {len(search_results)} results:\n")
    
    for item in search_results[:3]:  # Show first 3
        print(f"[{item['rank']}] {item['title']}")
        print(f"    URL: {item['link']}")
        print()


async def main():
    """Run examples."""
    print("\n🔍 Google Custom Searcher Examples\n")
    
    # Run standalone example
    await standalone_example()
    
    print("\n" + "=" * 60 + "\n")
    
    # Run flow example
    await flow_example()
    
    print("\n✅ Examples completed!\n")


if __name__ == "__main__":
    asyncio.run(main())

