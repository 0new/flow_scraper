#!/usr/bin/env python3
"""
Example: Comparing multiple scrapers

This shows how to compare different scrapers to find which
performs best for your use case.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tests.test_utils import TestPerson, compare_scrapers
from core.models import Person


async def compare_all_scrapers():
    """Compare all available scrapers on the same person"""
    print("\n" + "="*60)
    print("SCRAPER QUALITY COMPARISON")
    print("="*60)
    
    # Load all available scrapers
    scrapers = []
    
    try:
        from providers.scrapers.github import GitHubProvider
        scrapers.append(GitHubProvider())
        print("✓ Loaded GitHub scraper")
    except Exception as e:
        print(f"⚠️  Could not load GitHub scraper: {e}")
    
    try:
        from providers.scrapers.harvester import HarvesterProvider
        scrapers.append(HarvesterProvider())
        print("✓ Loaded Harvester scraper")
    except Exception as e:
        print(f"⚠️  Could not load Harvester scraper: {e}")
    
    try:
        from providers.scrapers.email_patterns import EmailPatternsProvider
        scrapers.append(EmailPatternsProvider())
        print("✓ Loaded Email Patterns scraper")
    except Exception as e:
        print(f"⚠️  Could not load Email Patterns scraper: {e}")
    
    try:
        from providers.scrapers.company_website import CompanyWebsiteProvider
        scrapers.append(CompanyWebsiteProvider())
        print("✓ Loaded Company Website scraper")
    except Exception as e:
        print(f"⚠️  Could not load Company Website scraper: {e}")
    
    try:
        from providers.scrapers.nitter import NitterProvider
        scrapers.append(NitterProvider())
        print("✓ Loaded Nitter scraper")
    except Exception as e:
        print(f"⚠️  Could not load Nitter scraper: {e}")
    
    if not scrapers:
        print("\n❌ No scrapers available to test")
        return
    
    print(f"\n📋 Testing {len(scrapers)} scraper(s)\n")
    
    # Test with tech founder
    person = TestPerson.tech_founder()
    results = compare_scrapers(scrapers, person)
    
    return results


async def compare_by_persona():
    """Compare scrapers across different personas"""
    print("\n" + "="*60)
    print("COMPARISON BY PERSONA TYPE")
    print("="*60)
    
    personas = [
        ("Tech Founder", TestPerson.tech_founder()),
        ("Enterprise Executive", TestPerson.enterprise_exec()),
        ("Software Engineer", TestPerson.engineer()),
    ]
    
    # Load scrapers
    scrapers = []
    try:
        from providers.scrapers.github import GitHubProvider
        scrapers.append(GitHubProvider())
    except:
        pass
    
    try:
        from providers.scrapers.email_patterns import EmailPatternsProvider
        scrapers.append(EmailPatternsProvider())
    except:
        pass
    
    if not scrapers:
        print("❌ No scrapers available")
        return
    
    print(f"\nTesting {len(scrapers)} scraper(s) on {len(personas)} persona(s)\n")
    
    # Test each persona
    for persona_name, person in personas:
        print(f"\n{'='*60}")
        print(f"PERSONA: {persona_name}")
        print(f"{'='*60}")
        print(f"{person.name} @ {person.company} ({person.title})")
        print("-" * 60)
        
        for scraper in scrapers:
            try:
                result = await scraper.scrape(person)
                success = "✓" if result.is_successful() else "✗"
                print(f"{success} {scraper.name:20s} | "
                      f"Emails: {len(result.emails):2d} | "
                      f"Confidence: {result.confidence:5.1f}% | "
                      f"Time: {result.execution_time:5.2f}s")
            except Exception as e:
                print(f"✗ {scraper.name:20s} | Error: {str(e)[:40]}")
    
    print(f"\n{'='*60}\n")


async def quality_benchmark():
    """Run a benchmark to assess scraper quality"""
    print("\n" + "="*60)
    print("SCRAPER QUALITY BENCHMARK")
    print("="*60)
    
    # Test data - replace with real test cases
    test_cases = [
        Person(
            linkedin_url="https://linkedin.com/in/test1",
            name="John Doe",
            company="Acme Corp",
            title="Engineer"
        ),
        Person(
            linkedin_url="https://linkedin.com/in/test2",
            name="Jane Smith",
            company="TechStart",
            title="Founder"
        ),
    ]
    
    # Load scrapers
    scrapers = []
    try:
        from providers.scrapers.email_patterns import EmailPatternsProvider
        scrapers.append(EmailPatternsProvider())
    except:
        pass
    
    if not scrapers or not test_cases:
        print("⚠️  Need scrapers and test cases for benchmark")
        return
    
    print(f"\nBenchmarking {len(scrapers)} scraper(s) on {len(test_cases)} case(s)\n")
    
    # Run benchmark
    results = {}
    for scraper in scrapers:
        scraper_name = scraper.name
        results[scraper_name] = {
            'total_emails': 0,
            'avg_confidence': 0.0,
            'success_rate': 0.0,
            'avg_time': 0.0,
            'errors': 0
        }
        
        total_confidence = 0
        total_time = 0
        successes = 0
        
        for person in test_cases:
            try:
                result = await scraper.scrape(person)
                
                results[scraper_name]['total_emails'] += len(result.emails)
                total_confidence += result.confidence
                total_time += result.execution_time
                
                if result.is_successful():
                    successes += 1
            except Exception as e:
                results[scraper_name]['errors'] += 1
        
        # Calculate averages
        results[scraper_name]['avg_confidence'] = total_confidence / len(test_cases)
        results[scraper_name]['avg_time'] = total_time / len(test_cases)
        results[scraper_name]['success_rate'] = (successes / len(test_cases)) * 100
    
    # Display results
    print(f"\n{'='*60}")
    print("BENCHMARK RESULTS")
    print(f"{'='*60}\n")
    
    for scraper_name, metrics in results.items():
        print(f"🔹 {scraper_name}:")
        print(f"   Total Emails: {metrics['total_emails']}")
        print(f"   Avg Confidence: {metrics['avg_confidence']:.1f}%")
        print(f"   Success Rate: {metrics['success_rate']:.1f}%")
        print(f"   Avg Time: {metrics['avg_time']:.2f}s")
        print(f"   Errors: {metrics['errors']}")
        print()
    
    print(f"{'='*60}\n")


async def main():
    """Run comparison tests"""
    print("\n" + "🔬 " + "="*58)
    print("SCRAPER QUALITY COMPARISON SUITE")
    print("="*60)
    
    # Run comparisons
    await compare_all_scrapers()
    
    # Uncomment for more detailed comparisons
    # await compare_by_persona()
    # await quality_benchmark()
    
    print("\n" + "="*60)
    print("✅ Comparison completed")
    print("="*60)
    print("\nUse these comparisons to:")
    print("  1. Choose best scrapers for your use case")
    print("  2. Identify which scrapers work for different personas")
    print("  3. Optimize your provider order in config")
    print("  4. Set appropriate confidence thresholds")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

