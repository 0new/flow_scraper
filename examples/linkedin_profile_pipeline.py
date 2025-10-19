"""
LinkedIn Profile Pipeline Example

Demonstrates the complete HTML→JSON→Generation→Search→Scrape→Validate pipeline
using rich LinkedIn profile data to inform better generation and search strategies.
"""

import asyncio
import json
from pathlib import Path
from typing import List, Dict, Any

from core.models import Person, LinkedInProfile
from core.flow.flow import Flow
from core.registry import registry
from providers.scrapers.linkedin_html_scraper import LinkedInHTMLScraper
from core.generators.linkedin_profile_generator import LinkedInProfileGenerator
from utils.linkedin_html_utils import (
    convert_html_to_profile_json,
    batch_convert_html_to_json,
    load_linkedin_profile_json,
    save_linkedin_profile_json
)


async def example_1_html_to_json_conversion():
    """
    Example 1: Convert LinkedIn HTML to structured JSON profile
    
    This demonstrates the first step of the pipeline - extracting rich
    profile data from HTML and saving it as structured JSON.
    """
    print("\n" + "="*60)
    print("EXAMPLE 1: HTML → JSON Conversion")
    print("="*60)
    
    # Convert single HTML file to JSON
    html_file = Path("sample_profile.html")
    json_output = Path("sample_profile.json")
    
    try:
        print(f"Converting {html_file} to {json_output}...")
        profile = convert_html_to_profile_json(html_file, json_output)
        
        print(f"✅ Successfully converted HTML to JSON")
        print(f"   Profile: {profile.full_name}")
        print(f"   Company: {profile.get_current_company()}")
        print(f"   Experience: {len(profile.experience)} positions")
        print(f"   Education: {len(profile.education)} entries")
        print(f"   Skills: {len(profile.skills)} skills")
        print(f"   Emails: {len(profile.emails)} found")
        print(f"   Twitter: {len(profile.twitter_handles)} handles")
        
    except Exception as e:
        print(f"❌ Conversion failed: {e}")
        print("Note: This example requires a valid LinkedIn HTML file")


async def example_2_batch_html_to_json():
    """
    Example 2: Batch convert multiple HTML files to JSON profiles
    """
    print("\n" + "="*60)
    print("EXAMPLE 2: Batch HTML → JSON Conversion")
    print("="*60)
    
    html_directory = Path("html_files")
    json_directory = Path("json_profiles")
    
    try:
        print(f"Converting all HTML files in {html_directory}...")
        results = batch_convert_html_to_json(html_directory, json_directory)
        
        successful = sum(1 for r in results if r['success'])
        print(f"✅ Batch conversion complete: {successful}/{len(results)} successful")
        
        for result in results:
            if result['success']:
                print(f"   ✓ {Path(result['html_file']).name} → {Path(result['json_file']).name}")
                print(f"     Profile: {result['profile_name']} @ {result['company']}")
            else:
                print(f"   ✗ {Path(result['html_file']).name} - {result['error']}")
        
    except Exception as e:
        print(f"❌ Batch conversion failed: {e}")
        print("Note: This example requires HTML files in the html_files directory")


async def example_3_profile_aware_generation():
    """
    Example 3: Use LinkedIn profile data for better generation
    
    This demonstrates how the LinkedInProfileGenerator uses rich profile
    data to create more accurate email patterns and search queries.
    """
    print("\n" + "="*60)
    print("EXAMPLE 3: Profile-Aware Generation")
    print("="*60)
    
    # Load a profile from JSON
    json_file = Path("sample_profile.json")
    
    try:
        print(f"Loading profile from {json_file}...")
        profile = load_linkedin_profile_json(json_file)
        
        print(f"Profile: {profile.full_name}")
        print(f"Current Company: {profile.get_current_company()}")
        print(f"Technical Skills: {profile.get_technical_skills()}")
        
        # Create generator
        generator = LinkedInProfileGenerator()
        
        # Create person and context
        person = Person(
            linkedin_url=profile.linkedin_url or "unknown",
            name=profile.full_name
        )
        context = {'linkedin_profile': profile}
        
        # Generate candidates
        print("\nGenerating email patterns and search queries...")
        generated = await generator.generate(person, context)
        
        # Display email patterns
        print(f"\n📧 EMAIL PATTERNS ({len(generated['email_patterns'])}):")
        for pattern in generated['email_patterns'][:5]:  # Show first 5
            print(f"   • {pattern['pattern']} (confidence: {pattern['confidence']}%)")
            print(f"     Source: {pattern['source']}, Domain: {pattern.get('domain', 'N/A')}")
        
        # Display search queries
        print(f"\n🔍 SEARCH QUERIES ({len(generated['search_queries'])}):")
        for query in generated['search_queries'][:5]:  # Show first 5
            print(f"   • \"{query['query']}\" (confidence: {query['confidence']}%)")
            print(f"     Source: {query['source']}")
        
        # Display social handles
        print(f"\n🐦 SOCIAL HANDLES ({len(generated['social_handles'])}):")
        for handle in generated['social_handles'][:5]:  # Show first 5
            print(f"   • @{handle['handle']} on {handle['platform']} (confidence: {handle['confidence']}%)")
        
        # Display domains
        print(f"\n🌐 COMPANY DOMAINS: {generated['company_domains']}")
        print(f"🎓 EDUCATION DOMAINS: {generated['education_domains']}")
        
    except Exception as e:
        print(f"❌ Profile-aware generation failed: {e}")
        print("Note: This example requires a valid LinkedIn profile JSON file")


async def example_4_complete_pipeline():
    """
    Example 4: Complete HTML→JSON→Generate→Search→Scrape→Validate pipeline
    
    This demonstrates the full pipeline where:
    1. HTML is converted to structured profile JSON
    2. Profile data is used to generate better search queries
    3. Web search is performed with generated queries
    4. Additional sources are scraped
    5. Results are validated and consolidated
    """
    print("\n" + "="*60)
    print("EXAMPLE 4: Complete Pipeline")
    print("="*60)
    
    try:
        # Step 1: Extract profile from HTML
        print("Step 1: Extracting profile from HTML...")
        html_scraper = LinkedInHTMLScraper(store_in_context=True)
        person = Person(linkedin_url="https://linkedin.com/in/sample", name="Unknown")
        context = {'html_file': 'sample_profile.html', 'mode': 'detailed'}
        
        # This extracts profile and stores LinkedInProfile in context
        result1 = await html_scraper.scrape(person, context)
        
        if result1.error:
            print(f"❌ HTML extraction failed: {result1.error}")
            return
        
        # Get LinkedInProfile from context
        linkedin_profile = context.get('linkedin_profile')
        if not linkedin_profile:
            print("❌ No LinkedInProfile found in context")
            return
        
        print(f"✅ Profile extracted: {linkedin_profile.full_name}")
        print(f"   Company: {linkedin_profile.get_current_company()}")
        print(f"   Skills: {linkedin_profile.get_technical_skills()}")
        
        # Step 2: Update person with extracted data
        person.name = linkedin_profile.full_name
        person.company = linkedin_profile.get_current_company()
        
        # Step 3: Register components
        print("\nStep 2: Registering components...")
        registry.register_scraper("linkedin_html", html_scraper)
        registry.register_generator("linkedin_profile", LinkedInProfileGenerator())
        
        # Register other scrapers (mock for demonstration)
        class MockScraper:
            name = "github"
            def can_handle(self, person): return True
            async def scrape(self, person, context): 
                from core.base_scraper import BaseScraper
                return BaseScraper.create_result()
        
        registry.register_scraper("github", MockScraper())
        registry.register_scraper("company_website", MockScraper())
        
        # Step 4: Build flow with profile-aware generator
        print("Step 3: Building enrichment flow...")
        flow = (Flow(name="linkedin_enrichment_pipeline")
            .generate_with(["linkedin_profile"])  # Uses context['linkedin_profile']
            .search_with("google", query_template="{query}")
            .scrape_with(["github", "company_website"])
            .validate_with(["email_syntax", "deduplicator"]))
        
        print("Step 4: Executing flow...")
        # Execute flow (context already has linkedin_profile from step 1)
        final_result = await flow.execute(person, context)
        
        # Display results
        print(f"\n📊 FINAL RESULTS:")
        print(f"   Emails: {len(final_result.emails)}")
        for email in final_result.emails:
            print(f"     • {email.email} (confidence: {email.confidence}%)")
        
        print(f"   Twitter: {len(final_result.twitter_handles)}")
        for handle in final_result.twitter_handles:
            print(f"     • @{handle.handle} (confidence: {handle.confidence}%)")
        
        print(f"   Websites: {len(final_result.websites)}")
        for website in final_result.websites:
            print(f"     • {website}")
        
        print(f"   Overall Confidence: {final_result.confidence:.1f}%")
        print(f"   Execution Time: {final_result.execution_time:.2f}s")
        
    except Exception as e:
        print(f"❌ Complete pipeline failed: {e}")
        print("Note: This example requires valid HTML file and proper component registration")


async def example_5_json_based_workflow():
    """
    Example 5: JSON-based workflow (reuse existing profiles)
    
    This demonstrates how to load existing profile JSON files and use them
    in flows without re-extracting from HTML.
    """
    print("\n" + "="*60)
    print("EXAMPLE 5: JSON-Based Workflow")
    print("="*60)
    
    try:
        # Load profile from JSON
        json_file = Path("sample_profile.json")
        print(f"Loading profile from {json_file}...")
        profile = load_linkedin_profile_json(json_file)
        
        # Create person and context
        person = Person(
            linkedin_url=profile.linkedin_url or "unknown",
            name=profile.full_name,
            company=profile.get_current_company()
        )
        context = {'linkedin_profile': profile}
        
        # Register generator
        registry.register_generator("linkedin_profile", LinkedInProfileGenerator())
        
        # Create flow that only uses generation (no HTML scraping)
        flow = (Flow(name="json_based_enrichment")
            .generate_with(["linkedin_profile"])
            .search_with("google", query_template="{query}")
            .scrape_with(["github", "company_website"]))
        
        print("Executing JSON-based enrichment flow...")
        result = await flow.execute(person, context)
        
        print(f"✅ JSON-based workflow complete")
        print(f"   Generated queries: {len(context.get('search_queries', []))}")
        print(f"   Final emails: {len(result.emails)}")
        print(f"   Final twitter: {len(result.twitter_handles)}")
        
    except Exception as e:
        print(f"❌ JSON-based workflow failed: {e}")
        print("Note: This example requires a valid LinkedIn profile JSON file")


async def example_6_profile_analysis():
    """
    Example 6: Analyze LinkedIn profile data
    
    This demonstrates how to extract insights from LinkedIn profile data
    for better understanding of the person's professional background.
    """
    print("\n" + "="*60)
    print("EXAMPLE 6: Profile Analysis")
    print("="*60)
    
    try:
        # Load profile
        json_file = Path("sample_profile.json")
        profile = load_linkedin_profile_json(json_file)
        
        print(f"📋 PROFILE ANALYSIS: {profile.full_name}")
        print(f"{'='*50}")
        
        # Basic info
        print(f"Headline: {profile.headline}")
        print(f"Location: {profile.location}")
        print(f"Connections: {profile.connections_count}+")
        
        # Experience analysis
        print(f"\n💼 EXPERIENCE ({len(profile.experience)} positions):")
        for i, exp in enumerate(profile.experience[:3], 1):  # Show first 3
            status = "Current" if exp.is_current else "Past"
            duration = f"{exp.duration_years}y {exp.duration_months}m" if exp.duration_years else "Unknown"
            print(f"   {i}. {exp.title} at {exp.company_name}")
            print(f"      {status} • {duration} • {exp.location or 'Unknown location'}")
        
        # Education analysis
        print(f"\n🎓 EDUCATION ({len(profile.education)} entries):")
        for edu in profile.education:
            years = f"{edu.start_year}-{edu.end_year}" if edu.start_year and edu.end_year else "Unknown years"
            print(f"   • {edu.school}")
            print(f"     {edu.degree or 'Unknown degree'} • {years}")
        
        # Skills analysis
        technical_skills = profile.get_technical_skills()
        print(f"\n🛠️  SKILLS ({len(profile.skills)} total, {len(technical_skills)} technical):")
        print(f"   Technical: {', '.join(technical_skills[:5])}")
        print(f"   Top endorsed: {', '.join([s.name for s in sorted(profile.skills, key=lambda x: x.endorsements_count, reverse=True)[:3]])}")
        
        # Contact analysis
        print(f"\n📞 CONTACT INFO:")
        print(f"   Emails: {len(profile.emails)} found")
        print(f"   Phone: {profile.phone or 'Not found'}")
        print(f"   Websites: {len(profile.websites)} found")
        print(f"   Social: {len(profile.twitter_handles)} Twitter, {len(profile.instagram_handles)} Instagram")
        
        # Domain analysis
        company_domains = profile.get_company_domains()
        education_domains = profile.get_education_domains()
        print(f"\n🌐 DOMAIN ANALYSIS:")
        print(f"   Company domains: {', '.join(company_domains[:3])}")
        print(f"   Education domains: {', '.join(education_domains[:2])}")
        
    except Exception as e:
        print(f"❌ Profile analysis failed: {e}")
        print("Note: This example requires a valid LinkedIn profile JSON file")


async def main():
    """Run all pipeline examples."""
    print("LinkedIn Profile Pipeline Examples")
    print("="*60)
    print("This demonstrates the complete HTML→JSON→Generate→Search→Scrape pipeline")
    print("using rich LinkedIn profile data to inform better generation strategies.")
    
    # Run all examples
    await example_1_html_to_json_conversion()
    await example_2_batch_html_to_json()
    await example_3_profile_aware_generation()
    await example_4_complete_pipeline()
    await example_5_json_based_workflow()
    await example_6_profile_analysis()
    
    print("\n" + "="*60)
    print("All pipeline examples completed!")
    print("="*60)
    
    print("\nTo run actual pipelines:")
    print("1. Place LinkedIn HTML files in a directory")
    print("2. Use: python main.py scrape-linkedin-html --html-file <file>")
    print("3. Or use the programmatic examples above")


if __name__ == "__main__":
    asyncio.run(main())

