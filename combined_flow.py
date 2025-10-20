import asyncio
import json
from pathlib import Path
from typing import Dict, Any

from core.models import Person
from core.flow.flow import Flow
from core.registry import registry
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper
from core.flow.searchers import GoogleSearcher
from core.validators.social_profile_validator import RegexSocialValidator
from core.models import SocialProfileResult, EnrichmentResult
from dotenv import load_dotenv

load_dotenv()


async def combined_flow():
    print("=" * 60)
    print("COMBINED FLOW: LinkedIn Scraper + Search + Validation")
    print("=" * 60)

    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())

    try:
        from core.validators.email_syntax import EmailSyntaxValidator
        from core.validators.deduplicator import DeduplicatorValidator

        registry.register_validator("email_syntax", EmailSyntaxValidator())
        registry.register_validator("deduplicator", DeduplicatorValidator())

    html_file = "/mnt/c/Users/ABHISHEK/Downloads/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html"

    if not Path(html_file).exists():
        print(f"HTML file not found: {html_file}")
        return

    person = Person(
        linkedin_url="https://linkedin.com/in/test",
        name="Test Person",
        company="Test Company",
        title="Software Engineer",
    )

    print(f"Initial Person: {person.name} at {person.company}")

    context = {"html_file": html_file}
    flow = Flow(name="linkedin_html_with_validation", initial_context=context)
    flow.scrape_with(["linkedin_html"])
    flow.validate_with(["email_syntax", "deduplicator"])

    print("\nRunning LinkedIn Flow...")
    result = await flow.execute(person)

    print(f"\nLinkedIn Flow Results:")
    print(f"  Execution Time: {result.execution_time:.2f}s")
    print(f"  Confidence: {result.confidence:.1f}%")
    print(f"  Emails: {len(result.emails)}")
    print(f"  Social Profiles: {len(result.social_profiles)}")
    print(f"  Websites: {len(result.websites)}")

    if result.error:
        print(f"  Error: {result.error}")
        return

    print(f"\nEnriched Person After LinkedIn Flow:")
    print(f"  Name: {person.name}")
    print(f"  Company: {person.company}")
    print(f"  Title: {person.title}")
    print(f"  Location: {person.location}")
    print(f"  Emails: {person.emails}")
    print(f"  Social Profiles: {person.social_profiles}")

    if result.raw_data:
        print(f"\nProfile Summary:")
        raw = result.raw_data

        if raw.get("full_name"):
            print(f"  Name: {raw['full_name']}")
        if raw.get("headline"):
            print(f"  Headline: {raw['headline']}")
        if raw.get("location"):
            print(f"  Location: {raw['location']}")
        if raw.get("connections_count"):
            print(f"  Connections: {raw['connections_count']}+")

        if raw.get("experience"):
            print(f"  Experience: {len(raw['experience'])} positions")
            for i, exp in enumerate(raw["experience"][:3], 1):
                print(
                    f"    {i}. {exp.get('title', 'N/A')} at {exp.get('company_name', 'N/A')}"
                )

        if raw.get("education"):
            print(f"  Education: {len(raw['education'])} entries")
            for i, edu in enumerate(raw["education"][:2], 1):
                print(f"    {i}. {edu.get('school', 'N/A')}")

        if raw.get("skills"):
            print(f"  Skills: {len(raw['skills'])} skills")
            skill_names = [skill.get("name", "N/A") for skill in raw["skills"][:5]]
            print(f"    Top skills: {', '.join(skill_names)}")

    print(f"\n" + "=" * 60)
    print("SEARCH FLOW")
    print("=" * 60)

    searcher = GoogleSearcher()
    regex_validator = RegexSocialValidator()

    print(f"Searcher available: {searcher.is_available()}")
    print(f"API key present: {bool(searcher.api_key)}")
    print(f"CSE ID present: {bool(searcher.cse_id)}")

    search_query = f"{person.name} {person.company} x OR instagram"
    print(f"\nSearching for: {search_query}")

    try:
        search_result = await searcher.search(query=search_query)
        urls = search_result.raw_data.get("search_results", [])
        print(f"Found {len(urls)} URLs from Google search")

        if not urls:
            print("No URLs found, using fallback for demonstration...")
    except Exception as e:
        print(f"Error in Google search: {e}")
        print("Using fallback URLs for demonstration...")

    print(f"\nURLs found:")
    for i, url in enumerate(urls[:10], 1):
        print(f"  {i}. {url}")

    social_platforms = ["twitter.com", "x.com", "instagram.com", "github.com"]
    social_urls = [
        url
        for url in urls
        if any(platform in url.lower() for platform in social_platforms)
    ]

    print(f"\nFiltered to {len(social_urls)} social media URLs:")
    for url in social_urls:
        print(f"  {url}")

    if not social_urls:
        print("No social media URLs found")
        return

    print(f"\nValidating with RegexSocialValidator...")

    validated_profiles = []

    for i, url in enumerate(social_urls, 1):
        print(f"\nURL {i}: {url}")

        validation_result = regex_validator.validate(url)

        if validation_result.is_valid:
            print(f"  Platform: {validation_result.platform}")
            print(f"  Handle: {validation_result.handle}")
            print(f"  Confidence: {validation_result.confidence:.1f}%")

            social_profile = SocialProfileResult(
                platform=validation_result.platform,
                handle=validation_result.handle,
                source="combined_flow",
                confidence=validation_result.confidence,
                url=url,
                metadata={
                    **validation_result.metadata,
                    "search_source": "google_search",
                    "validation_method": "regex",
                },
            )
            validated_profiles.append(social_profile)

        else:
            print(
                f"  Invalid: {validation_result.metadata.get('error', 'Unknown error')}"
            )

    print(f"\nFinal Results Summary")
    print("=" * 60)

    print(f"Search Statistics:")
    print(f"  Total URLs found: {len(urls)}")
    print(f"  Social media URLs: {len(social_urls)}")
    print(f"  Valid profiles: {len(validated_profiles)}")

    if validated_profiles:
        print(f"\nValidated Social Media Profiles:")
        for i, profile in enumerate(validated_profiles, 1):
            print(f"\n  Profile {i}:")
            print(f"    Platform: {profile.platform}")
            print(f"    Handle: {profile.handle}")
            print(f"    URL: {profile.url}")
            print(f"    Confidence: {profile.confidence:.1f}%")
            print(f"    Source: {profile.source}")

    final_result = EnrichmentResult(
        source="combined_linkedin_search_validation",
        social_profiles=validated_profiles,
        raw_data={
            "search_query": search_query,
            "total_urls_found": len(urls),
            "social_urls_found": len(social_urls),
            "validated_profiles": len(validated_profiles),
            "all_urls": urls,
            "social_urls": social_urls,
            "linkedin_data": result.raw_data,
        },
    )

    print(f"\nCombined Flow Benefits:")
    print(f"  Automated LinkedIn profile extraction")
    print(f"  Automated search and validation pipeline")
    print(f"  Structured validation results")
    print(f"  Ready for further processing or storage")
    print(f"  Clean separation of concerns")
    print(f"  High confidence social media profile extraction")

    print(f"\nCombined flow completed successfully!")

    return final_result


if __name__ == "__main__":
    asyncio.run(combined_flow())
