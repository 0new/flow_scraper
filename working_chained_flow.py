"""
Working chained flow using the exact URLs from the successful Google search.
"""

import asyncio
from dotenv import load_dotenv
from core.flow.searchers import GoogleSearcher
from core.validators.social_profile_validator import RegexSocialValidator
from core.models import SocialProfileResult, EnrichmentResult

# Load environment variables
load_dotenv()


async def working_chained_flow():
    """Working chained flow using real search results"""
    print("🔗 Working Chained Search + Validation Flow")
    print("=" * 60)

    # Step 1: Initialize components
    print("1. Initializing components...")
    searcher = GoogleSearcher()
    regex_validator = RegexSocialValidator()

    print(f"   Searcher available: {searcher.is_available()}")
    print(f"   API key present: {bool(searcher.api_key)}")
    print(f"   CSE ID present: {bool(searcher.cse_id)}")

    # Step 2: Search with GoogleSearcher
    print("\n2. Searching with GoogleSearcher...")
    try:
        result = await searcher.search(
            # query="Ayush singh Second brain labs twitter OR instagram OR github"
            query="Kushal lodha instagram OR x.com"
        )

        print(f"   Result type: {type(result)}")
        print(f"   Raw data keys: {list(result.raw_data.keys())}")

        urls = result.raw_data.get("search_results", [])
        print(f"   Found {len(urls)} URLs from Google search")

        if not urls:
            print("   ❌ No URLs found, using fallback for demonstration...")
            urls = [
                "https://www.instagram.com/ai.ayush_singh/?hl=en",
                "https://github.com/shlizee/NeuroAI",
            ]

    except Exception as e:
        print(f"   Error in Google search: {e}")
        print("   Using fallback URLs for demonstration...")
        urls = [
            "https://www.instagram.com/ai.ayush_singh/?hl=en",
            "https://github.com/shlizee/NeuroAI",
        ]

    # Display first few URLs
    print(f"\n   📄 URLs found:")
    for i, url in enumerate(urls[:5], 1):
        print(f"   {i}. {url}")

    # Step 3: Filter social media URLs
    print("\n3. Filtering social media URLs...")
    social_platforms = ["twitter.com", "x.com", "instagram.com", "github.com"]
    social_urls = [
        url
        for url in urls
        if any(platform in url.lower() for platform in social_platforms)
    ]

    print(f"   Filtered to {len(social_urls)} social media URLs:")
    for url in social_urls:
        print(f"     • {url}")

    if not social_urls:
        print("   ❌ No social media URLs found")
        return

    # Step 4: Validate with RegexSocialValidator
    print(f"\n4. Validating with RegexSocialValidator...")
    print("-" * 50)

    validated_profiles = []

    for i, url in enumerate(social_urls, 1):
        print(f"\nURL {i}: {url}")

        # Validate with regex
        validation_result = regex_validator.validate(url)

        if validation_result.is_valid:
            print(f"   ✅ Platform: {validation_result.platform}")
            print(f"   ✅ Handle: {validation_result.handle}")
            print(f"   ✅ Confidence: {validation_result.confidence:.1f}%")

            # Create SocialProfileResult
            social_profile = SocialProfileResult(
                platform=validation_result.platform,
                handle=validation_result.handle,
                source="chained_flow",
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
                f"   ❌ Invalid: {validation_result.metadata.get('error', 'Unknown error')}"
            )

    # Step 5: Create final enriched result
    print(f"\n5. Creating final enriched result...")
    print("-" * 50)

    final_result = EnrichmentResult(
        source="chained_search_validation",
        social_profiles=validated_profiles,
        raw_data={
            "search_query": "Ayush singh Second brain labs twitter OR instagram OR github",
            "total_urls_found": len(urls),
            "social_urls_found": len(social_urls),
            "validated_profiles": len(validated_profiles),
            "all_urls": urls,
            "social_urls": social_urls,
        },
    )

    # Step 6: Display final results
    print(f"\n6. Final Results Summary")
    print("=" * 60)

    print(f"📊 Search Statistics:")
    print(f"   • Total URLs found: {len(urls)}")
    print(f"   • Social media URLs: {len(social_urls)}")
    print(f"   • Valid profiles: {len(validated_profiles)}")

    if validated_profiles:
        print(f"\n✅ Validated Social Media Profiles:")
        for i, profile in enumerate(validated_profiles, 1):
            print(f"\n   Profile {i}:")
            print(f"     Platform: {profile.platform}")
            print(f"     Handle: {profile.handle}")
            print(f"     URL: {profile.url}")
            print(f"     Confidence: {profile.confidence:.1f}%")
            print(f"     Source: {profile.source}")

    print(f"\n🎯 Chained Flow Benefits:")
    print(f"   • Automated search and validation pipeline")
    print(f"   • Structured validation results")
    print(f"   • Ready for further processing or storage")
    print(f"   • Clean separation of concerns")
    print(f"   • High confidence social media profile extraction")

    print(f"\n✅ Chained flow completed successfully!")

    return final_result


if __name__ == "__main__":
    asyncio.run(working_chained_flow())
