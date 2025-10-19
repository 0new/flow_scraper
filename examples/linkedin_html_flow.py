"""
LinkedIn HTML Flow Examples

Comprehensive examples demonstrating how to use the LinkedIn HTML scraper
in various flow patterns and standalone scenarios.

Usage:
    python examples/linkedin_html_flow.py
"""

import asyncio
import json
from pathlib import Path
from typing import List, Dict, Any

from core.models import Person
from core.flow.flow import Flow
from core.registry import registry
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper
from utils.linkedin_html_utils import find_html_files, validate_linkedin_html


async def example_1_standalone_usage():
    """
    Example 1: Standalone HTML scraper usage
    
    Demonstrates how to use the scraper directly without the flow system.
    """
    print("\n" + "="*60)
    print("EXAMPLE 1: Standalone HTML Scraper Usage")
    print("="*60)
    
    # Initialize scraper
    scraper = LinkedInHTMLScraper(default_mode="detailed")
    
    # Create a sample person
    person = Person(
        linkedin_url="https://linkedin.com/in/sample",
        name="Sample Person",
        company="Sample Company",
        title="Software Engineer"
    )
    
    # Example with HTML file path
    context = {
        'html_file': '/path/to/linkedin_profile.html',
        'mode': 'detailed'
    }
    
    print("Context with HTML file:")
    print(f"  Person: {person.name}")
    print(f"  HTML File: {context['html_file']}")
    print(f"  Mode: {context['mode']}")
    
    # Example with direct HTML content
    html_content = """
    <html>
        <head><title>John Doe | LinkedIn</title></head>
        <body>
            <h1 class="text-heading-xlarge">John Doe</h1>
            <div class="text-body-medium">Software Engineer at Acme Corp</div>
            <span class="text-body-small">San Francisco, CA</span>
            <a href="mailto:john@acme.com">john@acme.com</a>
            <a href="https://twitter.com/johndoe">@johndoe</a>
        </body>
    </html>
    """
    
    context_direct = {
        'html_content': html_content,
        'mode': 'basic'
    }
    
    print("\nContext with direct HTML content:")
    print(f"  Person: {person.name}")
    print(f"  HTML Content: {len(html_content)} characters")
    print(f"  Mode: {context_direct['mode']}")
    
    print("\nTo run the scraper:")
    print("  result = await scraper.scrape(person, context)")
    print("  print(f'Found {len(result.emails)} emails')")
    print("  print(f'Found {len(result.twitter_handles)} Twitter handles')")


async def example_2_html_scraper_with_validators():
    """
    Example 2: HTML scraper + validators flow
    
    Demonstrates how to combine the HTML scraper with validation components.
    """
    print("\n" + "="*60)
    print("EXAMPLE 2: HTML Scraper + Validators Flow")
    print("="*60)
    
    # Register components
    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())
    
    # Register validators (these would be imported from actual validator modules)
    try:
        from core.validators.email_syntax import EmailSyntaxValidator
        from core.validators.deduplicator import DeduplicatorValidator
        registry.register_validator("email_syntax", EmailSyntaxValidator())
        registry.register_validator("deduplicator", DeduplicatorValidator())
    except ImportError:
        print("Note: Validator modules not available, using mock validators")
        # Mock validators for demonstration
        class MockValidator:
            def can_validate(self, result): return True
            async def validate(self, result): return result
        registry.register_validator("email_syntax", MockValidator())
        registry.register_validator("deduplicator", MockValidator())
    
    # Create flow
    flow = (Flow(name="linkedin_html_with_validation")
        .scrape_with(["linkedin_html"])
        .validate_with(["email_syntax", "deduplicator"]))
    
    # Create person
    person = Person(
        linkedin_url="https://linkedin.com/in/sample",
        name="Sample Person"
    )
    
    # Context with HTML file
    context = {
        'html_file': '/path/to/linkedin_profile.html',
        'mode': 'detailed'
    }
    
    print("Flow Configuration:")
    print(f"  Name: {flow.name}")
    print(f"  Scrapers: {flow._scrapers}")
    print(f"  Validators: {flow._validators}")
    
    print("\nTo execute:")
    print("  result = await flow.execute(person, context)")
    print("  print(f'Validated {len(result.emails)} emails')")


async def example_3_multi_scraper_flow():
    """
    Example 3: Multi-scraper flow combining HTML data with other sources
    
    Demonstrates how to combine the HTML scraper with other scrapers in a flow.
    """
    print("\n" + "="*60)
    print("EXAMPLE 3: Multi-Scraper Flow")
    print("="*60)
    
    # Register components
    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())
    
    # Register other scrapers (these would be imported from actual scraper modules)
    try:
        from providers.scrapers.github import GitHubProvider
        from providers.scrapers.company_website import CompanyWebsiteProvider
        registry.register_scraper("github", GitHubProvider())
        registry.register_scraper("company_website", CompanyWebsiteProvider())
    except ImportError:
        print("Note: Other scraper modules not available, using mock scrapers")
        # Mock scrapers for demonstration
        class MockScraper:
            name = "mock_scraper"
            def can_handle(self, person): return True
            async def scrape(self, person, context): 
                from core.base_scraper import BaseScraper
                return BaseScraper.create_result()
        registry.register_scraper("github", MockScraper())
        registry.register_scraper("company_website", MockScraper())
    
    # Create flow with multiple scrapers
    flow = (Flow(name="multi_scraper_enrichment")
        .scrape_with(["linkedin_html", "github", "company_website"]))
    
    # Create person
    person = Person(
        linkedin_url="https://linkedin.com/in/sample",
        name="Sample Person",
        company="Acme Corp"
    )
    
    # Context with HTML file
    context = {
        'html_file': '/path/to/linkedin_profile.html',
        'mode': 'detailed'
    }
    
    print("Multi-Scraper Flow Configuration:")
    print(f"  Name: {flow.name}")
    print(f"  Scrapers: {flow._scrapers}")
    
    print("\nFlow will:")
    print("  1. Extract data from LinkedIn HTML file")
    print("  2. Search for GitHub profile")
    print("  3. Scrape company website for contact info")
    print("  4. Merge all results")
    
    print("\nTo execute:")
    print("  result = await flow.execute(person, context)")


async def example_4_batch_processing():
    """
    Example 4: Batch processing multiple HTML files
    
    Demonstrates how to process multiple LinkedIn HTML files in batch.
    """
    print("\n" + "="*60)
    print("EXAMPLE 4: Batch Processing Multiple HTML Files")
    print("="*60)
    
    # Initialize scraper
    scraper = LinkedInHTMLScraper(default_mode="detailed")
    
    # Find HTML files in directory
    html_directory = Path("/path/to/html_files")
    html_files = find_html_files(html_directory)
    
    print(f"Found {len(html_files)} HTML files in {html_directory}")
    
    # Process each file
    results = []
    
    for html_file in html_files:
        print(f"\nProcessing: {html_file.name}")
        
        # Create person (name will be extracted from HTML)
        person = Person(
            linkedin_url="https://linkedin.com/in/unknown",
            name="Unknown"  # Will be extracted from HTML
        )
        
        # Context for this file
        context = {
            'html_file': str(html_file),
            'mode': 'detailed'
        }
        
        try:
            # Run scraper
            result = await scraper.scrape(person, context)
            
            # Store results
            results.append({
                'file': html_file.name,
                'person': person,
                'result': result,
                'success': not result.error
            })
            
            print(f"  ✅ Success: {len(result.emails)} emails, {len(result.twitter_handles)} Twitter")
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            results.append({
                'file': html_file.name,
                'person': person,
                'result': None,
                'success': False,
                'error': str(e)
            })
    
    # Summary
    successful = sum(1 for r in results if r['success'])
    print(f"\n📊 BATCH PROCESSING SUMMARY:")
    print(f"  Total files: {len(results)}")
    print(f"  Successful: {successful}")
    print(f"  Failed: {len(results) - successful}")
    
    # Save results
    output_file = html_directory / "batch_results.json"
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump([
                {
                    'file': r['file'],
                    'success': r['success'],
                    'emails': [e.email for e in r['result'].emails] if r['result'] else [],
                    'twitter_handles': [t.handle for t in r['result'].twitter_handles] if r['result'] else [],
                    'error': r.get('error')
                }
                for r in results
            ], f, indent=2, ensure_ascii=False)
        print(f"  Results saved to: {output_file}")
    except Exception as e:
        print(f"  Warning: Could not save results: {e}")


async def example_5_flow_with_generators():
    """
    Example 5: Flow with generators + HTML scraper + validators
    
    Demonstrates a complete flow with generation, scraping, and validation.
    """
    print("\n" + "="*60)
    print("EXAMPLE 5: Complete Flow with Generators")
    print("="*60)
    
    # Register all components
    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())
    
    # Register generators
    try:
        from core.generators.email_patterns import EmailPatternsGenerator
        from core.generators.social_handles import SocialHandlesGenerator
        registry.register_generator("email_patterns", EmailPatternsGenerator())
        registry.register_generator("social_handles", SocialHandlesGenerator())
    except ImportError:
        print("Note: Generator modules not available, using mock generators")
        class MockGenerator:
            name = "mock_generator"
            def can_generate(self, person): return True
            async def generate(self, person): return {"mock_data": "generated"}
        registry.register_generator("email_patterns", MockGenerator())
        registry.register_generator("social_handles", MockGenerator())
    
    # Register validators
    try:
        from core.validators.email_syntax import EmailSyntaxValidator
        from core.validators.deduplicator import DeduplicatorValidator
        registry.register_validator("email_syntax", EmailSyntaxValidator())
        registry.register_validator("deduplicator", DeduplicatorValidator())
    except ImportError:
        print("Note: Validator modules not available, using mock validators")
        class MockValidator:
            def can_validate(self, result): return True
            async def validate(self, result): return result
        registry.register_validator("email_syntax", MockValidator())
        registry.register_validator("deduplicator", MockValidator())
    
    # Create complete flow
    flow = (Flow(name="complete_linkedin_enrichment")
        .generate_with(["email_patterns", "social_handles"])
        .scrape_with(["linkedin_html"])
        .validate_with(["email_syntax", "deduplicator"]))
    
    # Create person
    person = Person(
        linkedin_url="https://linkedin.com/in/sample",
        name="Sample Person",
        company="Acme Corp",
        title="Software Engineer"
    )
    
    # Context with HTML file
    context = {
        'html_file': '/path/to/linkedin_profile.html',
        'mode': 'detailed'
    }
    
    print("Complete Flow Configuration:")
    print(f"  Name: {flow.name}")
    print(f"  Generators: {flow._generators}")
    print(f"  Scrapers: {flow._scrapers}")
    print(f"  Validators: {flow._validators}")
    
    print("\nFlow will:")
    print("  1. Generate email patterns and social handle candidates")
    print("  2. Extract data from LinkedIn HTML file")
    print("  3. Validate emails and deduplicate results")
    print("  4. Return enriched person data")
    
    print("\nTo execute:")
    print("  result = await flow.execute(person, context)")


async def main():
    """Run all examples."""
    print("LinkedIn HTML Scraper Flow Examples")
    print("="*60)
    
    # Run all examples
    await example_1_standalone_usage()
    await example_2_html_scraper_with_validators()
    await example_3_multi_scraper_flow()
    await example_4_batch_processing()
    await example_5_flow_with_generators()
    
    print("\n" + "="*60)
    print("All examples completed!")
    print("="*60)
    
    print("\nTo run actual extractions:")
    print("1. Place LinkedIn HTML files in a directory")
    print("2. Use the CLI command: python main.py scrape-linkedin-html --html-file <file>")
    print("3. Or use the scraper programmatically as shown in the examples")


if __name__ == "__main__":
    asyncio.run(main())
