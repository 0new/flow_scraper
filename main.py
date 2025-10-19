#!/usr/bin/env python3
"""
AI SDR Data Enrichment Engine - CLI Interface

Usage:
    python main.py import <csv_file>      # Import LinkedIn URLs from CSV
    python main.py process                # Process all pending persons
    python main.py export <output_file>   # Export enriched data to CSV
    python main.py status                 # Show processing status
    python main.py clear                  # Clear all data (testing)
"""

import asyncio
import csv
import sys
from pathlib import Path
from typing import List
import logging
import json
from datetime import datetime

import click

from core.models import Person
from core.batch_processor import BatchProcessor
from core.flow.flow import Flow
from core.registry import registry
from storage.database import Database

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CLIState:
    """Maintain state between CLI commands"""
    
    def __init__(self):
        self.batch_processor = None
        self.db = None
        self.flow = None
    
    async def get_batch_processor(self) -> BatchProcessor:
        """Get or create batch processor"""
        if not self.batch_processor:
            self.db = Database("enrichment.db")
            await self.db.init()
            self.batch_processor = BatchProcessor(self.db)
        return self.batch_processor
    
    async def get_flow(self) -> Flow:
        """Get or create default flow"""
        if not self.flow:
            self.flow = (Flow("default", confidence_threshold=50.0)
                        .generate_with(["email_patterns", "social_handles"])
                        .search_with("multi", query="{name} {company} email")
                        .scrape_with(["github", "harvester"])
                        .validate_with(["deduplicator", "confidence_threshold"]))
        return self.flow


state = CLIState()


@click.group()
def cli():
    """AI SDR Data Enrichment Engine"""
    pass


@cli.command()
@click.argument('csv_file', type=click.Path(exists=True))
def import_urls(csv_file: str):
    """Import LinkedIn URLs from CSV"""
    try:
        persons = []
        
        with open(csv_file, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                person = Person(
                    linkedin_url=row.get('linkedin_url', '').strip(),
                    name=row.get('name', '').strip() or None,
                    company=row.get('company', '').strip() or None,
                    title=row.get('title', '').strip() or None,
                    location=row.get('location', '').strip() or None,
                )
                
                if person.linkedin_url:
                    persons.append(person)
        
        if not persons:
            click.echo("❌ No valid LinkedIn URLs found in CSV")
            return
        
        # Save to database
        async def _import():
            orch = await state.get_orchestrator()
            await orch.db.insert_persons(persons)
        
        asyncio.run(_import())
        click.echo(f"✅ Imported {len(persons)} LinkedIn URLs")
        
    except Exception as e:
        click.echo(f"❌ Error importing CSV: {e}")
        sys.exit(1)


@cli.command()
@click.option('--limit', default=100, help='Number of persons to process')
def process(limit: int):
    """Process pending LinkedIn URLs using the new Flow system"""
    
    async def _process():
        try:
            batch_processor = await state.get_batch_processor()
            flow = await state.get_flow()
            
            # Get pending persons
            pending = await batch_processor.get_pending_items(limit)
            
            if not pending:
                click.echo("ℹ️  No pending persons to process")
                return
            
            click.echo(f"🚀 Processing {len(pending)} persons with Flow system...")
            
            # Process batch using flow
            async def process_person(person):
                return await flow.execute(person)
            
            results = await batch_processor.process_batch(pending, process_person)
            
            # Show summary
            stats = batch_processor.get_stats()
            click.echo(f"\n📊 Results:")
            click.echo(f"  Processed: {stats['processed']}")
            click.echo(f"  Successful: {stats['successful']}")
            click.echo(f"  Success Rate: {stats['success_rate']:.1%}")
            click.echo(f"  Total Time: {stats['total_time']:.1f}s")
            
            # Show sample results
            if results:
                click.echo(f"\n📌 Sample Results (first 3):")
                for result in results[:3]:
                    if result:
                        emails = [e.email for e in result.emails]
                        twitter = [t.handle for t in result.social_profiles if t.platform == 'twitter']
                        click.echo(f"\n  {result.source}")
                        if emails:
                            click.echo(f"    Emails: {', '.join(emails)}")
                        if twitter:
                            click.echo(f"    Twitter: {', '.join(twitter)}")
                        click.echo(f"    Confidence: {result.confidence:.0f}%")
        
        except Exception as e:
            click.echo(f"❌ Error processing: {e}")
            logger.exception(e)
            sys.exit(1)
    
    asyncio.run(_process())


@cli.command()
@click.argument('output_file', type=click.Path())
def export(output_file: str):
    """Export enriched data to CSV"""
    
    async def _export():
        try:
            orch = await state.get_orchestrator()
            results = await orch.get_results()
            
            if not results:
                click.echo("ℹ️  No enriched results to export")
                return
            
            # Export to CSV
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                # Get headers from first result
                first_row = results[0].to_csv_row()
                writer = csv.DictWriter(f, fieldnames=first_row.keys())
                
                writer.writeheader()
                for result in results:
                    writer.writerow(result.to_csv_row())
            
            click.echo(f"✅ Exported {len(results)} results to {output_file}")
        
        except Exception as e:
            click.echo(f"❌ Error exporting: {e}")
            sys.exit(1)
    
    asyncio.run(_export())


@cli.command()
def status():
    """Show processing status"""
    
    async def _status():
        try:
            orch = await state.get_orchestrator()
            stats = orch.get_stats()
            
            click.echo("\n📊 Processing Status:")
            click.echo(f"  Total Persons: {stats['total_persons']}")
            click.echo(f"  Processed: {stats['processed']}")
            click.echo(f"  Successful: {stats['successful']}")
            click.echo(f"  Failed: {stats['failed']}")
            click.echo(f"  Success Rate: {stats['success_rate']:.1%}")
            click.echo(f"  Providers Loaded: {stats['providers_loaded']}")
            click.echo(f"  Total Time: {stats['total_time']:.1f}s")
        
        except Exception as e:
            click.echo(f"❌ Error getting status: {e}")
            sys.exit(1)
    
    asyncio.run(_status())


@cli.command()
def clear():
    """Clear all data (for testing)"""
    
    if click.confirm("⚠️  Clear all data? This cannot be undone."):
        async def _clear():
            try:
                orch = await state.get_orchestrator()
                await orch.db.clear_database()
                click.echo("✅ Database cleared")
            except Exception as e:
                click.echo(f"❌ Error clearing: {e}")
                sys.exit(1)
        
        asyncio.run(_clear())


@cli.command()
def test():
    """Test with sample data"""
    
    async def _test():
        try:
            orch = await state.get_orchestrator()
            
            # Create sample persons
            sample_persons = [
                Person(
                    linkedin_url="https://linkedin.com/in/john-doe-123",
                    name="John Doe",
                    company="Acme Corp",
                    title="Software Engineer"
                ),
                Person(
                    linkedin_url="https://linkedin.com/in/jane-smith-456",
                    name="Jane Smith",
                    company="TechStart Inc",
                    title="Product Manager"
                ),
            ]
            
            click.echo(f"🧪 Testing with {len(sample_persons)} sample persons...")
            await orch.db.insert_persons(sample_persons)
            
            # Process
            results = await orch.process_batch(sample_persons)
            
            click.echo(f"✅ Test completed")
            click.echo(f"   Results: {len(results)}")
        
        except Exception as e:
            click.echo(f"❌ Test failed: {e}")
            logger.exception(e)
            sys.exit(1)
    
    asyncio.run(_test())


@cli.command()
@click.argument('generator_name')
@click.option('--name', default='John Doe', help='Person name')
@click.option('--company', default='Acme Corp', help='Company name')
@click.option('--title', default='Software Engineer', help='Job title')
@click.option('--location', default=None, help='Location')
def test_generator(generator_name: str, name: str, company: str, title: str, location: str):
    """Test individual generator component
    
    Examples:
        python main.py test-generator email_patterns --name "John Doe" --company "Acme Corp"
        python main.py test-generator social_handles --name "Jane Smith" --company "TechStart"
        python main.py test-generator search_queries --name "Elon Musk" --company "Tesla"
    """
    
    async def _test_generator():
        try:
            # Register generators
            from core.generators.email_patterns import EmailPatternsGenerator
            from core.generators.social_handles import SocialHandlesGenerator
            from core.generators.search_queries import SearchQueriesGenerator
            
            registry.register_generator("email_patterns", EmailPatternsGenerator())
            registry.register_generator("social_handles", SocialHandlesGenerator())
            registry.register_generator("search_queries", SearchQueriesGenerator())
            
            generator = registry.get_generator(generator_name)
            if not generator:
                click.echo(f"❌ Generator '{generator_name}' not found")
                click.echo(f"\n📋 Available generators:")
                for available_name in registry.list_generators():
                    click.echo(f"  - {available_name}")
                sys.exit(1)
            
            # Create test person
            person = Person(
                linkedin_url=f"https://linkedin.com/in/test",
                name=name,
                company=company,
                title=title,
                location=location
            )
            
            click.echo(f"\n{'='*60}")
            click.echo(f"🧪 Testing Generator: {generator_name}")
            click.echo(f"{'='*60}")
            click.echo(f"Person: {name} @ {company}")
            click.echo(f"Title: {title}")
            if location:
                click.echo(f"Location: {location}")
            click.echo("-" * 60)
            
            # Run generator
            result = await generator.generate(person)
            
            # Display results
            click.echo(f"\n📊 GENERATED DATA:")
            for key, value in result.items():
                if isinstance(value, list):
                    click.echo(f"  {key}: {len(value)} items")
                    for i, item in enumerate(value[:5], 1):  # Show first 5
                        if isinstance(item, dict):
                            if 'email' in item:
                                click.echo(f"    {i}. {item['email']} (confidence: {item.get('confidence', 0):.0f}%)")
                            elif 'handle' in item:
                                click.echo(f"    {i}. @{item['handle']} (confidence: {item.get('confidence', 0):.0f}%)")
                            elif 'query' in item:
                                click.echo(f"    {i}. {item['query']} (confidence: {item.get('confidence', 0):.0f}%)")
                            else:
                                click.echo(f"    {i}. {item}")
                        else:
                            click.echo(f"    {i}. {item}")
                    if len(value) > 5:
                        click.echo(f"    ... and {len(value) - 5} more items")
                else:
                    click.echo(f"  {key}: {value}")
            
            click.echo(f"\n{'='*60}\n")
        
        except Exception as e:
            click.echo(f"\n❌ Test failed: {e}")
            logger.exception(e)
            sys.exit(1)
    
    asyncio.run(_test_generator())


@cli.command()
@click.argument('scraper_name')
@click.option('--name', default='John Doe', help='Person name')
@click.option('--company', default='Acme Corp', help='Company name')
@click.option('--title', default='Software Engineer', help='Job title')
@click.option('--linkedin', default='https://linkedin.com/in/test', help='LinkedIn URL')
@click.option('--location', default=None, help='Location')
def test_scraper(scraper_name: str, name: str, company: str, title: str, linkedin: str, location: str):
    """Test individual scraper component using the new architecture
    
    Examples:
        python main.py test-scraper github --name "Elon Musk" --company "Tesla"
        python main.py test-scraper harvester --name "John Doe" --company "Acme Corp"
        python main.py test-scraper apollo --name "Jane Smith" --company "TechStart"
    """
    
    async def _test_scraper():
        try:
            click.echo(f"\n🔍 Loading scraper: {scraper_name}...")
            
            # Register scrapers in the new architecture
            try:
                from providers.scrapers.github import GitHubProvider
                registry.register_scraper("github", GitHubProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.harvester import HarvesterProvider
                registry.register_scraper("harvester", HarvesterProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.company_website import CompanyWebsiteProvider
                registry.register_scraper("company_website", CompanyWebsiteProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.nitter import NitterProvider
                registry.register_scraper("nitter", NitterProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.apollo import ApolloScraper
                registry.register_scraper("apollo", ApolloScraper())
            except Exception:
                pass
            
            try:
                from providers.scrapers.apify_linkedin import ApifyLinkedInScraper
                registry.register_scraper("apify_linkedin", ApifyLinkedInScraper())
            except Exception:
                pass
            
            try:
                from providers.scrapers.linkedin_profile import LinkedInProfileScraper
                registry.register_scraper("linkedin_profile", LinkedInProfileScraper())
            except Exception:
                pass
            
            scraper = registry.get_scraper(scraper_name)
            if not scraper:
                click.echo(f"❌ Scraper '{scraper_name}' not found")
                click.echo(f"\n📋 Available scrapers:")
                for available_name in registry.list_scrapers():
                    click.echo(f"  - {available_name}")
                sys.exit(1)
                return
            
            # Create test person
            person = Person(
                linkedin_url=linkedin,
                name=name,
                company=company,
                title=title,
                location=location
            )
            
            click.echo(f"\n{'='*60}")
            click.echo(f"🧪 Testing Scraper: {scraper_name}")
            click.echo(f"{'='*60}")
            click.echo(f"Person: {name} @ {company}")
            click.echo(f"Title: {title}")
            click.echo(f"LinkedIn: {linkedin}")
            if location:
                click.echo(f"Location: {location}")
            click.echo("-" * 60)
            
            # Check if scraper can handle this person
            if not scraper.can_handle(person):
                click.echo(f"⚠️  Scraper reports it cannot handle this person")
                click.echo(f"   (May be missing API keys or required data)")
            
            # Run scraper with empty context
            result = await scraper.scrape(person, {})
            
            # Display results
            click.echo(f"\n📊 RESULTS:")
            click.echo(f"  Source: {result.source}")
            click.echo(f"  Emails Found: {len(result.emails)}")
            click.echo(f"  Social Profiles: {len(result.social_profiles)}")
            click.echo(f"  Websites: {len(result.websites)}")
            click.echo(f"  Overall Confidence: {result.confidence:.1f}%")
            click.echo(f"  Execution Time: {result.execution_time:.2f}s")
            
            if result.error:
                click.echo(f"  ❌ Error: {result.error}")
            
            if result.emails:
                click.echo(f"\n✉️  EMAILS DISCOVERED:")
                for i, email in enumerate(result.emails, 1):
                    verified = "✓ VERIFIED" if email.verified else ""
                    catch_all = "⚠️  CATCH-ALL" if email.is_catch_all else ""
                    click.echo(f"  {i}. {email.email}")
                    click.echo(f"     Confidence: {email.confidence:.0f}% | Source: {email.source} {verified} {catch_all}")
                    if email.metadata:
                        for key, value in email.metadata.items():
                            click.echo(f"     {key}: {value}")
            
            if result.social_profiles:
                click.echo(f"\n🐦 SOCIAL PROFILES:")
                for i, profile in enumerate(result.social_profiles, 1):
                    click.echo(f"  {i}. {profile.platform}: @{profile.handle}")
                    click.echo(f"     Confidence: {profile.confidence:.0f}% | Source: {profile.source}")
                    if profile.url:
                        click.echo(f"     URL: {profile.url}")
                    if profile.name:
                        click.echo(f"     Name: {profile.name}")
                    if profile.bio:
                        bio_preview = profile.bio[:100] + "..." if len(profile.bio) > 100 else profile.bio
                        click.echo(f"     Bio: {bio_preview}")
            
            if result.websites:
                click.echo(f"\n🌐 WEBSITES:")
                for i, website in enumerate(result.websites, 1):
                    click.echo(f"  {i}. {website}")
            
            if result.raw_data:
                click.echo(f"\n🔍 RAW DATA:")
                for key, value in result.raw_data.items():
                    click.echo(f"  {key}: {value}")
            
            # Quality summary
            click.echo(f"\n{'='*60}")
            click.echo(f"📈 QUALITY ASSESSMENT:")
            
            if result.emails:
                avg_confidence = sum(e.confidence for e in result.emails) / len(result.emails)
                click.echo(f"  Email Quality: {avg_confidence:.1f}% average confidence")
                verified_count = sum(1 for e in result.emails if e.verified)
                if verified_count:
                    click.echo(f"  ✓ {verified_count} email(s) SMTP verified")
            
            if result.social_profiles:
                avg_confidence = sum(p.confidence for p in result.social_profiles) / len(result.social_profiles)
                click.echo(f"  Social Profiles Quality: {avg_confidence:.1f}% average confidence")
            
            if result.is_successful():
                click.echo(f"  ✅ Scraper found data successfully")
            else:
                click.echo(f"  ⚠️  No data found")
            
            click.echo(f"{'='*60}\n")
        
        except Exception as e:
            click.echo(f"\n❌ Test failed: {e}")
            logger.exception(e)
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    asyncio.run(_test_scraper())


@cli.command()
@click.argument('query')
@click.option('--engines', default='google,bing', help='Comma-separated search engines')
@click.option('--max-results', default=10, help='Max results per engine')
def test_search(query: str, engines: str, max_results: int):
    """Test search functionality without scraper
    
    Examples:
        python main.py test-search "John Doe Acme Corp email"
        python main.py test-search "Jane Smith TechStart contact" --engines google
        python main.py test-search "Elon Musk Tesla" --max-results 20
    """
    
    async def _test_search():
        try:
            from utils.search import SearchUtils
            
            # Check API configuration
            api_config = SearchUtils.check_api_configuration()
            
            click.echo(f"\n{'='*60}")
            click.echo(f"🔍 Testing Search")
            click.echo(f"{'='*60}")
            click.echo(f"Query: {query}")
            click.echo(f"Engines: {engines}")
            click.echo(f"Max Results per Engine: {max_results}")
            click.echo(f"\n📡 API Configuration:")
            click.echo(f"  Google API: {'✅ Enabled' if api_config['google_api'] else '❌ Not configured (using scraping)'}")
            click.echo(f"  SerpAPI: {'✅ Enabled' if api_config['serpapi'] else '❌ Not configured'}")
            click.echo(f"  Bing API: {'✅ Enabled' if api_config['bing_api'] else '❌ Not configured'}")
            click.echo("-" * 60)
            
            engine_list = [e.strip() for e in engines.split(',')]
            
            click.echo(f"\n⏳ Searching...")
            urls = await SearchUtils.multi_search(
                query,
                engines=engine_list,
                max_results_per_engine=max_results
            )
            
            click.echo(f"\n📊 RESULTS:")
            click.echo(f"  Total URLs Found: {len(urls)}")
            click.echo(f"  Engines Used: {', '.join(engine_list)}")
            
            if urls:
                click.echo(f"\n🔗 URLs:")
                for i, url in enumerate(urls, 1):
                    click.echo(f"  {i}. {url}")
                
                # Analyze domains
                from utils.search import SearchUtils as SU
                domains = {}
                for url in urls:
                    domain = SU.get_domain_from_url(url)
                    domains[domain] = domains.get(domain, 0) + 1
                
                click.echo(f"\n📈 Domain Distribution:")
                sorted_domains = sorted(domains.items(), key=lambda x: x[1], reverse=True)
                for domain, count in sorted_domains[:10]:
                    click.echo(f"  {domain}: {count} URL(s)")
            else:
                click.echo(f"\n⚠️  No URLs found")
                click.echo(f"  Possible reasons:")
                click.echo(f"  - Search engines blocked/rate limited")
                click.echo(f"  - Query too specific")
                click.echo(f"  - Network issues")
            
            click.echo(f"\n{'='*60}\n")
        
        except Exception as e:
            click.echo(f"\n❌ Search test failed: {e}")
            logger.exception(e)
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    asyncio.run(_test_search())


@cli.command()
@click.option('--name', default='John Doe', help='Person name')
@click.option('--company', default='Acme Corp', help='Company name')
def compare_scrapers(name: str, company: str):
    """Compare all available scrapers on the same person
    
    Example:
        python main.py compare-scrapers --name "Elon Musk" --company "Tesla"
    """
    
    async def _compare():
        try:
            # Create test person
            person = Person(
                linkedin_url=f"https://linkedin.com/in/test",
                name=name,
                company=company,
                title="Test Title"
            )
            
            click.echo(f"\n{'='*60}")
            click.echo(f"🔬 COMPARING ALL SCRAPERS")
            click.echo(f"{'='*60}")
            click.echo(f"Person: {name} @ {company}")
            click.echo("-" * 60)
            
            # Load all scrapers
            scrapers = {}
            
            try:
                from providers.scrapers.github import GitHubProvider
                scrapers['github'] = GitHubProvider()
            except:
                pass
            
            try:
                from providers.scrapers.harvester import HarvesterProvider
                scrapers['harvester'] = HarvesterProvider()
            except:
                pass
            
            try:
                from providers.scrapers.company_website import CompanyWebsiteProvider
                scrapers['company_website'] = CompanyWebsiteProvider()
            except:
                pass
            
            try:
                from providers.scrapers.nitter import NitterProvider
                scrapers['nitter'] = NitterProvider()
            except:
                pass
            
            try:
                from providers.scrapers.email_patterns import EmailPatternsProvider
                scrapers['email_patterns'] = EmailPatternsProvider()
            except:
                pass
            
            # Load custom
            try:
                from utils.discovery import ProviderDiscovery
                custom = ProviderDiscovery.discover_providers('providers/custom')
                for custom_name, provider_class in custom.items():
                    try:
                        scrapers[custom_name] = provider_class()
                    except:
                        pass
            except:
                pass
            
            if not scrapers:
                click.echo("❌ No scrapers found")
                return
            
            click.echo(f"\n⏳ Running {len(scrapers)} scraper(s)...\n")
            
            # Run all scrapers
            results = {}
            for scraper_name, scraper in scrapers.items():
                click.echo(f"Testing {scraper_name}...", nl=False)
                try:
                    result = await scraper.scrape(person)
                    results[scraper_name] = result
                    click.echo(f" ✓ ({result.execution_time:.1f}s)")
                except Exception as e:
                    click.echo(f" ✗ Error: {e}")
                    results[scraper_name] = None
            
            # Compare results
            click.echo(f"\n{'='*60}")
            click.echo("📊 COMPARISON RESULTS")
            click.echo(f"{'='*60}\n")
            
            # Sort by confidence
            sorted_results = sorted(
                [(name, result) for name, result in results.items() if result],
                key=lambda x: x[1].confidence,
                reverse=True
            )
            
            for scraper_name, result in sorted_results:
                click.echo(f"🔹 {scraper_name}:")
                click.echo(f"   Confidence: {result.confidence:.1f}%")
                click.echo(f"   Emails: {len(result.emails)} | Social: {len(result.social_profiles)} | Websites: {len(result.websites)}")
                click.echo(f"   Time: {result.execution_time:.2f}s")
                if result.error:
                    click.echo(f"   Error: {result.error}")
                if result.emails:
                    for email in result.emails[:3]:
                        click.echo(f"     • {email.email} ({email.confidence:.0f}%)")
                click.echo()
            
            # Summary
            click.echo(f"{'='*60}")
            click.echo("🏆 WINNER:")
            if sorted_results:
                winner_name, winner_result = sorted_results[0]
                click.echo(f"  {winner_name}")
                click.echo(f"  Confidence: {winner_result.confidence:.1f}%")
                click.echo(f"  Found: {len(winner_result.emails)} emails, {len(winner_result.social_profiles)} social profiles")
            else:
                click.echo(f"  No successful scrapers")
            click.echo(f"{'='*60}\n")
        
        except Exception as e:
            click.echo(f"\n❌ Comparison failed: {e}")
            logger.exception(e)
            sys.exit(1)
    
    asyncio.run(_compare())


@cli.command()
@click.argument('searcher_name')
@click.option('--name', default='John Doe', help='Person name')
@click.option('--company', default='Acme Corp', help='Company name')
@click.option('--title', default='Software Engineer', help='Job title')
@click.option('--query-template', default='"{name}" "{company}" email', help='Query template')
def test_search_quality(searcher_name: str, name: str, company: str, title: str, query_template: str):
    """Test searcher component quality in the new Flow architecture
    
    Shows query generated, URLs found, and relevance scores.
    This replaces the old test-search-quality command.
    
    Examples:
        python main.py test-search-quality multi --name "Elon Musk" --company "Tesla"
        python main.py test-search-quality google --name "Jane Smith" --company "TechStart"
        python main.py test-search-quality bing --query-template "{name} {company} contact"
    """
    
    async def _test_search_quality():
        try:
            click.echo(f"\n🔍 Loading searcher: {searcher_name}...")
            
            # Create searcher
            from core.flow.searchers import GoogleSearcher, BingSearcher, SerpAPISearcher, MultiSearcher
            
            searchers = {
                'google': GoogleSearcher(),
                'bing': BingSearcher(),
                'serpapi': SerpAPISearcher(),
                'multi': MultiSearcher()
            }
            
            if searcher_name not in searchers:
                click.echo(f"❌ Searcher '{searcher_name}' not found")
                click.echo(f"\n📋 Available searchers:")
                for available_name in sorted(searchers.keys()):
                    click.echo(f"  - {available_name}")
                sys.exit(1)
                return
            
            searcher = searchers[searcher_name]
            
            # Create test person
            person = Person(
                linkedin_url=f"https://linkedin.com/in/test",
                name=name,
                company=company,
                title=title
            )
            
            # Build query from template
            query = query_template
            query = query.replace("{name}", person.name or "")
            query = query.replace("{company}", person.company or "")
            query = query.replace("{title}", person.title or "")
            query = query.replace("{location}", person.location or "")
            query = query.strip()
            
            click.echo(f"\n{'='*60}")
            click.echo(f"🔍 Testing Search Quality: {searcher_name}")
            click.echo(f"{'='*60}")
            click.echo(f"Person: {name} @ {company}")
            click.echo(f"Title: {title}")
            click.echo(f"Query: {query}")
            click.echo("-" * 60)
            
            # Run search
            click.echo(f"\n⏳ Searching...")
            urls = await searcher.search(query, max_results=10)
            
            # Score URL relevance
            from utils.search import SearchUtils
            scored_urls = SearchUtils.score_urls(urls, person=person)
            
            # Display results
            click.echo(f"\n📝 QUERY GENERATED:")
            click.echo(f"  {query}")
            
            click.echo(f"\n🔗 URLS FOUND ({len(urls)}):")
            click.echo(f"  Total URLs: {len(urls)}")
            high_quality = sum(1 for _, s in scored_urls if s > 50)
            low_quality = sum(1 for _, s in scored_urls if s < 20)
            avg_score = sum(s for _, s in scored_urls) / len(scored_urls) if scored_urls else 0
            click.echo(f"  High Quality (>50): {high_quality}")
            click.echo(f"  Low Quality (<20): {low_quality}")
            click.echo(f"  Average Score: {avg_score:.1f}")
            
            click.echo(f"\n📊 TOP 10 URLS (by relevance score):")
            for i, (url, score) in enumerate(scored_urls[:10], 1):
                quality = "🟢" if score > 50 else "🟡" if score > 20 else "🔴"
                click.echo(f"  {i}. {quality} [{score:.0f}] {url}")
            
            if len(scored_urls) > 10:
                click.echo(f"  ... and {len(scored_urls) - 10} more URLs")
            
            # Quality summary
            click.echo(f"\n{'='*60}")
            click.echo(f"💡 QUALITY ASSESSMENT:")
            
            if len(urls) == 0:
                click.echo(f"  ⚠️  No URLs found - check query or API configuration")
            elif avg_score > 40:
                click.echo(f"  ✅ Good search quality - URLs are relevant")
            elif avg_score > 20:
                click.echo(f"  ⚠️  Medium search quality - some URLs may not be relevant")
            else:
                click.echo(f"  ❌ Poor search quality - most URLs appear irrelevant")
            
            if high_quality > 0:
                click.echo(f"  ✓ Found {high_quality} high-quality URLs")
            
            click.echo(f"\n💡 NEXT STEPS:")
            click.echo(f"  1. Review query - is it specific enough?")
            click.echo(f"  2. Check URL quality - do they look relevant?")
            click.echo(f"  3. Test extraction on top URLs:")
            click.echo(f"     python main.py test-extraction <scraper_name> --url \"<url>\"")
            click.echo(f"  4. Test full flow:")
            click.echo(f"     python main.py test-scraper <scraper_name> --name \"{name}\" --company \"{company}\"")
            click.echo(f"{'='*60}\n")
        
        except Exception as e:
            click.echo(f"\n❌ Test failed: {e}")
            logger.exception(e)
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    asyncio.run(_test_search_quality())


@cli.command()
@click.argument('scraper_name')
@click.option('--url', default=None, help='URL to fetch and extract from')
@click.option('--html-file', default=None, help='HTML file to extract from')
@click.option('--name', default='John Doe', help='Person name')
@click.option('--company', default='Acme Corp', help='Company name')
@click.option('--title', default='Software Engineer', help='Job title')
def test_extraction(scraper_name: str, url: str, html_file: str, name: str, company: str, title: str):
    """Test scraper component extraction logic independently in the new Flow architecture
    
    Provide either --url or --html-file to test extraction.
    This replaces the old test-extraction command.
    
    Examples:
        python main.py test-extraction github --url "https://github.com/user"
        python main.py test-extraction harvester --html-file "test_page.html"
    """
    
    async def _test_extraction():
        try:
            if not url and not html_file:
                click.echo("❌ Must provide either --url or --html-file")
                sys.exit(1)
                return
            
            click.echo(f"\n🔍 Loading scraper: {scraper_name}...")
            
            # Register scrapers in the new architecture
            try:
                from providers.scrapers.github import GitHubProvider
                registry.register_scraper("github", GitHubProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.harvester import HarvesterProvider
                registry.register_scraper("harvester", HarvesterProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.company_website import CompanyWebsiteProvider
                registry.register_scraper("company_website", CompanyWebsiteProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.nitter import NitterProvider
                registry.register_scraper("nitter", NitterProvider())
            except Exception:
                pass
            
            try:
                from providers.scrapers.apollo import ApolloScraper
                registry.register_scraper("apollo", ApolloScraper())
            except Exception:
                pass
            
            try:
                from providers.scrapers.apify_linkedin import ApifyLinkedInScraper
                registry.register_scraper("apify_linkedin", ApifyLinkedInScraper())
            except Exception:
                pass
            
            try:
                from providers.scrapers.linkedin_profile import LinkedInProfileScraper
                registry.register_scraper("linkedin_profile", LinkedInProfileScraper())
            except Exception:
                pass
            
            # Load custom scrapers
            try:
                from utils.discovery import ProviderDiscovery
                custom = ProviderDiscovery.discover_providers('providers/custom')
                for custom_name, provider_class in custom.items():
                    try:
                        registry.register_scraper(custom_name, provider_class())
                    except Exception as e:
                        logger.debug(f"Could not instantiate {custom_name}: {e}")
            except Exception as e:
                logger.debug(f"Could not load custom providers: {e}")
            
            scraper = registry.get_scraper(scraper_name)
            if not scraper:
                click.echo(f"❌ Scraper '{scraper_name}' not found")
                click.echo(f"\n📋 Available scrapers:")
                for available_name in registry.list_scrapers():
                    click.echo(f"  - {available_name}")
                sys.exit(1)
                return
            
            # Create test person
            person = Person(
                linkedin_url=f"https://linkedin.com/in/test",
                name=name,
                company=company,
                title=title
            )
            
            click.echo(f"\n{'='*60}")
            click.echo(f"🧪 Testing Extraction: {scraper_name}")
            click.echo(f"{'='*60}")
            click.echo(f"Person: {name} @ {company}")
            click.echo(f"Title: {title}")
            
            # Prepare context
            context = {}
            
            # Load content
            if url:
                click.echo(f"Source: {url}")
                click.echo("-" * 60)
                click.echo(f"\n⏳ Fetching and extracting...")
                context['urls'] = [url]
            else:
                click.echo(f"Source: {html_file}")
                click.echo("-" * 60)
                
                # Read HTML file
                from pathlib import Path
                html_path = Path(html_file)
                if not html_path.exists():
                    click.echo(f"❌ File not found: {html_file}")
                    sys.exit(1)
                    return
                
                with open(html_path, 'r', encoding='utf-8') as f:
                    html_content = f.read()
                
                click.echo(f"\n⏳ Extracting from HTML...")
                context['html_content'] = html_content
            
            # Run scraper with context
            result = await scraper.scrape(person, context)
            
            # Display results
            click.echo(f"\n📊 EXTRACTION RESULTS:")
            click.echo(f"  Emails Found: {len(result.emails)}")
            click.echo(f"  Social Profiles: {len(result.social_profiles)}")
            click.echo(f"  Websites: {len(result.websites)}")
            click.echo(f"  Overall Confidence: {result.confidence:.1f}%")
            click.echo(f"  Execution Time: {result.execution_time:.2f}s")
            
            if result.error:
                click.echo(f"  ❌ Error: {result.error}")
            
            if result.emails:
                click.echo(f"\n✉️  EMAILS EXTRACTED:")
                for i, email in enumerate(result.emails, 1):
                    verified = "✓ VERIFIED" if email.verified else ""
                    catch_all = "⚠️  CATCH-ALL" if email.is_catch_all else ""
                    click.echo(f"  {i}. {email.email}")
                    click.echo(f"     Confidence: {email.confidence:.0f}% | Source: {email.source} {verified} {catch_all}")
            
            if result.social_profiles:
                click.echo(f"\n🐦 SOCIAL PROFILES:")
                for i, profile in enumerate(result.social_profiles, 1):
                    click.echo(f"  {i}. {profile.platform}: @{profile.handle}")
                    click.echo(f"     Confidence: {profile.confidence:.0f}% | Source: {profile.source}")
            
            if result.websites:
                click.echo(f"\n🌐 WEBSITES:")
                for i, website in enumerate(result.websites, 1):
                    click.echo(f"  {i}. {website}")
            
            # Quality assessment
            click.echo(f"\n{'='*60}")
            click.echo(f"📈 QUALITY ASSESSMENT:")
            
            if result.is_successful():
                if result.emails:
                    avg_confidence = sum(e.confidence for e in result.emails) / len(result.emails)
                    click.echo(f"  Email Quality: {avg_confidence:.1f}% average confidence")
                    
                click.echo(f"  ✅ Extraction successful")
            else:
                click.echo(f"  ⚠️  No data extracted")
                click.echo(f"\n💡 DEBUGGING TIPS:")
                click.echo(f"  1. Check if the HTML contains the expected data")
                click.echo(f"  2. Review extraction logic in scraper's _scrape() method")
                click.echo(f"  3. Test with a different URL or HTML file")
                click.echo(f"  4. Test full flow:")
                click.echo(f"     python main.py test-scraper {scraper_name} --name \"{name}\" --company \"{company}\"")
            
            click.echo(f"{'='*60}\n")
        
        except Exception as e:
            click.echo(f"\n❌ Test failed: {e}")
            logger.exception(e)
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    asyncio.run(_test_extraction())


@cli.command()
@click.option('--name', default='Ayush Singh', help='Person name')
@click.option('--company', default='Second Brain Labs', help='Company name')
@click.option('--title', default='Co-Founder', help='Job title')
@click.option('--location', default='Bengaluru, Karnataka, India', help='Location')
@click.option('--linkedin-url', default=None, help='LinkedIn URL (optional)')
@click.option('--output', default='linkedin_profile_output.json', help='Output JSON file')
@click.option('--use-workflow', is_flag=True, help='Use full workflow instead of just scraper')
def test_linkedin_profile(name: str, company: str, title: str, location: str, 
                         linkedin_url: str, output: str, use_workflow: bool):
    """Test the LinkedIn Profile Scraper with comprehensive JSON output
    
    This command demonstrates the comprehensive JSON output structure
    that includes full_name, headline, location, profile_photo_url,
    experience, education, skills, contact_info, emails, twitter, and instagram.
    
    Examples:
        python main.py test-linkedin-profile --name "Ayush Singh" --company "Second Brain Labs"
        python main.py test-linkedin-profile --linkedin-url "https://linkedin.com/in/ayush-singh" --use-workflow
    """
    
    async def _test():
        try:
            click.echo(f"\n{'='*80}")
            click.echo(f"🧪 Testing LinkedIn Profile Scraper")
            click.echo(f"{'='*80}")
            click.echo(f"Name: {name}")
            click.echo(f"Company: {company}")
            click.echo(f"Title: {title}")
            click.echo(f"Location: {location}")
            if linkedin_url:
                click.echo(f"LinkedIn URL: {linkedin_url}")
            click.echo(f"Output: {output}")
            click.echo(f"Use Workflow: {use_workflow}")
            click.echo("-" * 80)
            
            # Create person object
            person = Person(
                name=name,
                company=company,
                title=title,
                location=location,
                linkedin_url=linkedin_url
            )
            
            if use_workflow:
                # Use full workflow
                click.echo("\n🚀 Running LinkedIn Profile Workflow...")
                from workflows.linkedin_profile_workflow import LinkedInProfileWorkflow
                workflow = LinkedInProfileWorkflow()
                result = await workflow.process_person(person)
                
                if result.success and result.profile:
                    click.echo(f"\n✅ Workflow completed successfully!")
                    click.echo(f"   Confidence: {result.profile.confidence_score:.1f}%")
                    click.echo(f"   Execution Time: {result.execution_time:.2f}s")
                    
                    # Export result
                    workflow.results = [result]
                    workflow.export_results(output)
                    
                    # Display summary
                    _display_profile_summary(result.profile)
                else:
                    click.echo(f"\n❌ Workflow failed: {result.error}")
            else:
                # Use just the scraper
                click.echo("\n🔍 Running LinkedIn Profile Scraper...")
                from providers.scrapers.linkedin_profile import LinkedInProfileScraper
                scraper = LinkedInProfileScraper()
                
                if not linkedin_url:
                    click.echo("❌ LinkedIn URL is required for direct scraper testing")
                    return
                
                # Add LinkedIn URL to context
                context = {"linkedin_url": linkedin_url}
                
                enrichment_result = await scraper.scrape(person, context)
                
                if enrichment_result.error:
                    click.echo(f"\n❌ Scraping failed: {enrichment_result.error}")
                    return
                
                click.echo(f"\n✅ Scraping completed successfully!")
                click.echo(f"   Confidence: {enrichment_result.confidence:.1f}%")
                click.echo(f"   Execution Time: {enrichment_result.execution_time:.2f}s")
                click.echo(f"   Emails Found: {len(enrichment_result.emails)}")
                click.echo(f"   Social Profiles: {len(enrichment_result.social_profiles)}")
                click.echo(f"   Websites: {len(enrichment_result.websites)}")
                
                # Export raw data
                if enrichment_result.raw_data:
                    with open(output, 'w', encoding='utf-8') as f:
                        json.dump(enrichment_result.raw_data, f, indent=2, ensure_ascii=False)
                    click.echo(f"\n💾 Raw data exported to {output}")
                
                # Display detailed results
                _display_enrichment_results(enrichment_result)
            
            click.echo(f"\n{'='*80}")
            click.echo("✅ Test completed successfully!")
            click.echo(f"{'='*80}\n")
            
        except Exception as e:
            click.echo(f"\n❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
    
    asyncio.run(_test())


def _display_profile_summary(profile):
    """Display a summary of the LinkedIn profile data."""
    click.echo(f"\n📊 PROFILE SUMMARY:")
    click.echo(f"  Full Name: {profile.full_name}")
    click.echo(f"  Headline: {profile.headline}")
    click.echo(f"  Location: {profile.location}")
    click.echo(f"  Profile Photo: {'✅' if profile.profile_photo_url else '❌'}")
    click.echo(f"  Experience Entries: {len(profile.experience)}")
    click.echo(f"  Education Entries: {len(profile.education)}")
    click.echo(f"  Skills: {len(profile.skills)}")
    click.echo(f"  Emails: {len(profile.emails)}")
    click.echo(f"  Twitter: {len(profile.twitter)}")
    click.echo(f"  Instagram: {len(profile.instagram)}")
    
    if profile.emails:
        click.echo(f"\n✉️  EMAILS:")
        for email in profile.emails:
            click.echo(f"    • {email}")
    
    if profile.twitter:
        click.echo(f"\n🐦 TWITTER:")
        for handle in profile.twitter:
            click.echo(f"    • @{handle}")
    
    if profile.instagram:
        click.echo(f"\n📸 INSTAGRAM:")
        for handle in profile.instagram:
            click.echo(f"    • @{handle}")
    
    if profile.experience:
        click.echo(f"\n💼 EXPERIENCE:")
        for i, exp in enumerate(profile.experience[:3], 1):  # Show first 3
            click.echo(f"    {i}. {exp.title} at {exp.company_name}")
            if exp.date_range.start_date:
                click.echo(f"       {exp.date_range.start_date} - {exp.date_range.end_date or 'Present'}")


def _display_enrichment_results(result):
    """Display enrichment results."""
    click.echo(f"\n📊 ENRICHMENT RESULTS:")
    
    if result.emails:
        click.echo(f"\n✉️  EMAILS:")
        for email in result.emails:
            verified = "✓ VERIFIED" if email.verified else ""
            click.echo(f"    • {email.email} (confidence: {email.confidence:.0f}%) {verified}")
    
    if result.social_profiles:
        click.echo(f"\n🐦 SOCIAL PROFILES:")
        for profile in result.social_profiles:
            click.echo(f"    • {profile.platform}: @{profile.handle} (confidence: {profile.confidence:.0f}%)")
            if profile.url:
                click.echo(f"      URL: {profile.url}")
    
    if result.websites:
        click.echo(f"\n🌐 WEBSITES:")
        for website in result.websites:
            click.echo(f"    • {website}")


@cli.command()
@click.option('--html-file', required=True, help='Path to LinkedIn HTML file')
@click.option('--mode', type=click.Choice(['basic', 'detailed']), default='detailed', help='Extraction mode')
@click.option('--name', default=None, help='Person name (optional, will be extracted from HTML)')
@click.option('--company', default=None, help='Company name (optional)')
@click.option('--title', default=None, help='Job title (optional)')
@click.option('--linkedin-url', default=None, help='LinkedIn URL (optional, will be extracted from HTML)')
def scrape_linkedin_html(html_file: str, mode: str, name: str, company: str, title: str, linkedin_url: str):
    """Scrape LinkedIn profile from SingleFile HTML export
    
    Examples:
        python main.py scrape-linkedin-html --html-file profile.html
        python main.py scrape-linkedin-html --html-file profile.html --mode basic
        python main.py scrape-linkedin-html --html-file profile.html --name "John Doe" --company "Acme Corp"
    """
    
    async def _scrape_linkedin_html():
        nonlocal name, linkedin_url
        try:
            from scrapers.linkedin_html_scraper import LinkedInHTMLScraper
            from utils.linkedin_html_utils import validate_linkedin_html, extract_profile_name_from_html, extract_linkedin_url_from_html
            
            click.echo(f"\n🔍 LinkedIn HTML Scraper")
            click.echo(f"{'='*50}")
            click.echo(f"HTML File: {html_file}")
            click.echo(f"Mode: {mode}")
            
            # Validate HTML file
            html_path = Path(html_file)
            if not html_path.exists():
                click.echo(f"❌ Error: HTML file not found: {html_file}")
                return
            
            # Read and validate HTML content
            try:
                html_content = html_path.read_text(encoding='utf-8')
            except Exception as e:
                click.echo(f"❌ Error reading HTML file: {e}")
                return
            
            if not validate_linkedin_html(html_content):
                click.echo("⚠️  Warning: HTML content doesn't appear to be a LinkedIn profile")
                if not click.confirm("Continue anyway?"):
                    return
            
            # Extract person info from HTML if not provided
            if name is None or not name:
                extracted_name = extract_profile_name_from_html(html_content)
                if extracted_name:
                    name = extracted_name
                    click.echo(f"📝 Extracted name: {name}")
                else:
                    name = "Unknown"
            
            if linkedin_url is None or not linkedin_url:
                extracted_url = extract_linkedin_url_from_html(html_content)
                if extracted_url:
                    linkedin_url = extracted_url
                    click.echo(f"🔗 Extracted LinkedIn URL: {linkedin_url}")
                else:
                    linkedin_url = "https://linkedin.com/in/unknown"
            
            # Create Person object
            person = Person(
                linkedin_url=linkedin_url,
                name=name,
                company=company,
                title=title
            )
            
            # Initialize scraper
            scraper = LinkedInHTMLScraper()
            
            # Prepare context
            context = {
                'html_file': html_file,
                'mode': mode
            }
            
            click.echo(f"\n⏳ Extracting data...")
            click.echo(f"Person: {person.name}")
            if person.company:
                click.echo(f"Company: {person.company}")
            if person.title:
                click.echo(f"Title: {person.title}")
            
            # Run scraper
            result = await scraper.scrape(person, context)
            
            # Display results
            click.echo(f"\n📊 EXTRACTION RESULTS:")
            click.echo(f"  Execution Time: {result.execution_time:.2f}s")
            click.echo(f"  Overall Confidence: {result.confidence:.1f}%")
            
            if result.error:
                click.echo(f"  ❌ Error: {result.error}")
                return
            
            # Display emails
            if result.emails:
                click.echo(f"\n📧 EMAILS FOUND ({len(result.emails)}):")
                for email in result.emails:
                    click.echo(f"    • {email.email} (confidence: {email.confidence:.0f}%)")
            else:
                click.echo(f"\n📧 No emails found")
            
            # Display social profiles
            if result.social_profiles:
                click.echo(f"\n🐦 SOCIAL PROFILES ({len(result.social_profiles)}):")
                for profile in result.social_profiles:
                    click.echo(f"    • {profile.platform}: @{profile.handle} (confidence: {profile.confidence:.0f}%)")
                    if profile.url:
                        click.echo(f"      URL: {profile.url}")
            else:
                click.echo(f"\n🐦 No social profiles found")
            
            # Display websites
            if result.websites:
                click.echo(f"\n🌐 WEBSITES ({len(result.websites)}):")
                for website in result.websites:
                    click.echo(f"    • {website}")
            else:
                click.echo(f"\n🌐 No websites found")
            
            # Display raw data summary
            if result.raw_data:
                click.echo(f"\n📋 PROFILE DATA SUMMARY:")
                raw = result.raw_data
                
                if raw.get('full_name'):
                    click.echo(f"    Name: {raw['full_name']}")
                if raw.get('headline'):
                    click.echo(f"    Headline: {raw['headline']}")
                if raw.get('location'):
                    click.echo(f"    Location: {raw['location']}")
                if raw.get('connections_count'):
                    click.echo(f"    Connections: {raw['connections_count']}+")
                
                if raw.get('experience'):
                    click.echo(f"    Experience: {len(raw['experience'])} positions")
                if raw.get('education'):
                    click.echo(f"    Education: {len(raw['education'])} entries")
                if raw.get('skills'):
                    click.echo(f"    Skills: {len(raw['skills'])} skills")
            
            # Save results to JSON file
            output_file = html_path.with_suffix('.json')
            try:
                import json
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump({
                        'person': {
                            'name': person.name,
                            'company': person.company,
                            'title': person.title,
                            'linkedin_url': person.linkedin_url
                        },
                        'extraction_result': {
                            'emails': [{'email': e.email, 'confidence': e.confidence, 'source': e.source} for e in result.emails],
                            'social_profiles': [{'platform': p.platform, 'handle': p.handle, 'confidence': p.confidence, 'url': p.url} for p in result.social_profiles],
                            'websites': result.websites,
                            'confidence': result.confidence,
                            'execution_time': result.execution_time
                        },
                        'raw_data': result.raw_data
                    }, f, indent=2, ensure_ascii=False)
                click.echo(f"\n💾 Results saved to: {output_file}")
            except Exception as e:
                click.echo(f"⚠️  Warning: Could not save results to JSON: {e}")
            
            click.echo(f"\n✅ Extraction complete!")
            
        except Exception as e:
            click.echo(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    asyncio.run(_scrape_linkedin_html())


@cli.command()
@click.option('--html-file', required=True, help='Path to LinkedIn HTML file')
@click.option('--json-output', required=True, help='Path for output JSON file')
def convert_html_to_profile_json(html_file: str, json_output: str):
    """Convert LinkedIn HTML to structured profile JSON
    
    Examples:
        python main.py convert-html-to-profile-json --html-file profile.html --json-output profile.json
        python main.py convert-html-to-profile-json --html-file profile.html --json-output profiles/profile.json
    """
    
    async def _convert_html_to_json():
        try:
            from utils.linkedin_html_utils import convert_html_to_profile_json
            from pathlib import Path
            
            click.echo(f"\n🔄 HTML to JSON Conversion")
            click.echo(f"{'='*50}")
            click.echo(f"HTML File: {html_file}")
            click.echo(f"JSON Output: {json_output}")
            
            # Convert HTML to JSON
            html_path = Path(html_file)
            json_path = Path(json_output)
            
            # Create output directory if needed
            json_path.parent.mkdir(parents=True, exist_ok=True)
            
            click.echo(f"\n⏳ Converting HTML to structured JSON...")
            profile = convert_html_to_profile_json(html_path, json_path)
            
            # Display profile summary
            click.echo(f"\n📊 PROFILE SUMMARY:")
            click.echo(f"  Name: {profile.full_name}")
            click.echo(f"  Headline: {profile.headline}")
            click.echo(f"  Location: {profile.location}")
            click.echo(f"  Current Company: {profile.get_current_company()}")
            click.echo(f"  Experience: {len(profile.experience)} positions")
            click.echo(f"  Education: {len(profile.education)} entries")
            click.echo(f"  Skills: {len(profile.skills)} skills")
            click.echo(f"  Emails: {len(profile.emails)} found")
            click.echo(f"  Twitter: {len(profile.twitter_handles)} handles")
            click.echo(f"  Instagram: {len(profile.instagram_handles)} handles")
            
            # Display technical skills
            technical_skills = profile.get_technical_skills()
            if technical_skills:
                click.echo(f"  Technical Skills: {', '.join(technical_skills[:5])}")
            
            # Display company domains
            company_domains = profile.get_company_domains()
            if company_domains:
                click.echo(f"  Company Domains: {', '.join(company_domains[:3])}")
            
            click.echo(f"\n✅ Conversion complete!")
            click.echo(f"   JSON saved to: {json_path}")
            click.echo(f"   File size: {json_path.stat().st_size:,} bytes")
            
        except Exception as e:
            click.echo(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    asyncio.run(_convert_html_to_json())


if __name__ == '__main__':
    cli()
