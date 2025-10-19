"""
Experimentation script showing how to use the new four-component architecture.

This script demonstrates how to use Generator, Scraper, and Validator components
directly for rapid testing and experimentation, including manual short-circuiting logic.
"""

import asyncio
import logging
from core.models import Person
from core.registry import registry
from core.flow.flow import Flow

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def experiment_with_components():
    """Demonstrate using components directly for experimentation"""

    # Create a test person
    person = Person(
        linkedin_url="https://linkedin.com/in/john-doe-123",
        name="John Doe",
        company="Acme Corp",
        title="Software Engineer",
        location="San Francisco, CA",
    )

    print("🧪 EXPERIMENTING WITH FOUR-COMPONENT ARCHITECTURE")
    print("=" * 60)

    # 1. Register components
    await register_components()

    # 2. Test individual components
    await test_generators(person)
    await test_scrapers(person)
    await test_validators(person)

    # 3. Test Flow orchestration
    await test_flow_orchestration(person)

    # 4. Test manual short-circuiting
    await test_manual_short_circuiting(person)


async def register_components():
    """Register all available components"""
    print("\n📝 REGISTERING COMPONENTS")
    print("-" * 30)

    # Register generators
    from core.generators.email_patterns import EmailPatternsGenerator
    from core.generators.social_handles import SocialHandlesGenerator
    from core.generators.search_queries import SearchQueriesGenerator

    registry.register_generator("email_patterns", EmailPatternsGenerator())
    registry.register_generator("social_handles", SocialHandlesGenerator())
    registry.register_generator("search_queries", SearchQueriesGenerator())

    # Register validators
    from core.validators.smtp_validator import SMTPValidator
    from core.validators.confidence_threshold import ConfidenceThresholdValidator
    from core.validators.email_syntax import EmailSyntaxValidator
    from core.validators.deduplicator import DeduplicatorValidator

    registry.register_validator("smtp_validator", SMTPValidator())
    registry.register_validator(
        "confidence_threshold", ConfidenceThresholdValidator(min_confidence=60.0)
    )
    registry.register_validator("email_syntax", EmailSyntaxValidator())
    registry.register_validator("deduplicator", DeduplicatorValidator())

    # Register scrapers (stub implementations)
    # from providers.scrapers.apollo import ApolloScraper
    # from providers.scrapers.apify_linkedin import ApifyLinkedInScraper

    # registry.register_scraper("apollo", ApolloScraper())
    # registry.register_scraper("apify_linkedin", ApifyLinkedInScraper())

    print(f"✅ Registered {len(registry.list_generators())} generators")
    print(f"✅ Registered {len(registry.list_validators())} validators")
    print(f"✅ Registered {len(registry.list_scrapers())} scrapers")


async def test_generators(person: Person):
    """Test individual generators"""
    print(f"\n🔧 TESTING GENERATORS")
    print("-" * 30)

    for generator_name in registry.list_generators():
        generator = registry.get_generator(generator_name)
        print(f"\nTesting {generator_name}:")

        try:
            result = await generator.generate(person)
            print(f"  Generated: {list(result.keys())}")

            # Show sample data
            for key, value in result.items():
                if isinstance(value, list) and value:
                    print(f"    {key}: {len(value)} items")
                    if isinstance(value[0], dict):
                        sample = value[0]
                        if "email" in sample:
                            print(
                                f"      Sample: {sample['email']} (confidence: {sample.get('confidence', 0):.0f}%)"
                            )
                        elif "handle" in sample:
                            print(
                                f"      Sample: @{sample['handle']} (confidence: {sample.get('confidence', 0):.0f}%)"
                            )
                        elif "query" in sample:
                            print(
                                f"      Sample: {sample['query']} (confidence: {sample.get('confidence', 0):.0f}%)"
                            )
                elif isinstance(value, dict):
                    print(f"    {key}: {value}")

        except Exception as e:
            print(f"  ❌ Error: {e}")


async def test_scrapers(person: Person):
    """Test individual scrapers"""
    print(f"\n🔍 TESTING SCRAPERS")
    print("-" * 30)

    for scraper_name in registry.list_scrapers():
        scraper = registry.get_scraper(scraper_name)
        print(f"\nTesting {scraper_name}:")

        try:
            if scraper.can_handle(person):
                result = await scraper.scrape(person, {})
                print(
                    f"  Found: {len(result.emails)} emails, {len(result.social_profiles)} social profiles"
                )
                print(f"  Confidence: {result.confidence:.1f}%")
                print(f"  Execution time: {result.execution_time:.2f}s")

                if result.emails:
                    print(f"    Sample email: {result.emails[0].email}")
                if result.social_profiles:
                    print(
                        f"    Sample social: {result.social_profiles[0].platform}: @{result.social_profiles[0].handle}"
                    )
            else:
                print(f"  ⚠️  Cannot handle this person")

        except Exception as e:
            print(f"  ❌ Error: {e}")


async def test_validators(person: Person):
    """Test individual validators"""
    print(f"\n✅ TESTING VALIDATORS")
    print("-" * 30)

    # Create a sample result to validate
    from core.models import EnrichmentResult, EmailResult, SocialProfileResult

    sample_result = EnrichmentResult(
        emails=[
            EmailResult("john.doe@acme.com", "test", 80.0),
            EmailResult("jdoe@acme.com", "test", 70.0),
            EmailResult("invalid-email", "test", 50.0),  # Invalid syntax
        ],
        social_profiles=[
            SocialProfileResult("twitter", "johndoe", "test", 85.0),
            SocialProfileResult("twitter", "jdoe", "test", 75.0),
        ],
        websites=["https://acme.com", "https://acme.com/about"],  # Duplicate
        confidence=75.0,
    )

    print(
        f"Original result: {len(sample_result.emails)} emails, {len(sample_result.social_profiles)} social profiles"
    )

    for validator_name in registry.list_validators():
        validator = registry.get_validator(validator_name)
        print(f"\nTesting {validator_name}:")

        try:
            if validator.can_validate(sample_result):
                validated_result = await validator.validate(sample_result)
                print(
                    f"  After validation: {len(validated_result.emails)} emails, {len(validated_result.social_profiles)} social profiles"
                )
                print(f"  Confidence: {validated_result.confidence:.1f}%")

                # Show what was filtered/changed
                if len(validated_result.emails) != len(sample_result.emails):
                    print(
                        f"    Emails filtered: {len(sample_result.emails) - len(validated_result.emails)}"
                    )
                if len(validated_result.social_profiles) != len(
                    sample_result.social_profiles
                ):
                    print(
                        f"    Social profiles filtered: {len(sample_result.social_profiles) - len(validated_result.social_profiles)}"
                    )
            else:
                print(f"  ⚠️  Cannot validate this result")

        except Exception as e:
            print(f"  ❌ Error: {e}")


async def test_flow_orchestration(person: Person):
    """Test Flow orchestration"""
    print(f"\n🔄 TESTING FLOW ORCHESTRATION")
    print("-" * 30)

    # Create a custom flow
    flow = (
        Flow("experiment_flow", confidence_threshold=70.0)
        .generate_with(["email_patterns", "social_handles"])
        .search_with("multi", query_template="{name} {company} email")
        .scrape_with(["apollo", "apify_linkedin"])
        .validate_with(["email_syntax", "deduplicator", "confidence_threshold"])
    )

    print(f"Flow configuration: {flow.describe()}")

    try:
        result = await flow.execute(person)
        print(f"\nFlow result:")
        print(f"  Source: {result.source}")
        print(f"  Emails: {len(result.emails)}")
        print(f"  Social Profiles: {len(result.social_profiles)}")
        print(f"  Websites: {len(result.websites)}")
        print(f"  Confidence: {result.confidence:.1f}%")
        print(f"  Execution time: {result.execution_time:.2f}s")

    except Exception as e:
        print(f"❌ Flow execution error: {e}")


async def test_manual_short_circuiting(person: Person):
    """Test manual short-circuiting logic"""
    print(f"\n⚡ TESTING MANUAL SHORT-CIRCUITING")
    print("-" * 30)

    # Simulate running multiple scrapers with short-circuiting
    scrapers_to_try = ["apollo", "apify_linkedin"]
    confidence_threshold = 80.0

    print(f"Trying scrapers: {scrapers_to_try}")
    print(f"Confidence threshold: {confidence_threshold}%")

    best_result = None
    best_confidence = 0.0

    for scraper_name in scrapers_to_try:
        scraper = registry.get_scraper(scraper_name)
        if not scraper or not scraper.can_handle(person):
            print(f"  {scraper_name}: Skipped (not available or can't handle)")
            continue

        try:
            print(f"  {scraper_name}: Running...")
            result = await scraper.scrape(person, {})

            print(
                f"    Found: {len(result.emails)} emails, confidence: {result.confidence:.1f}%"
            )

            if result.confidence > best_confidence:
                best_result = result
                best_confidence = result.confidence
                print(f"    ✅ New best result!")

            # Short-circuit if we reach threshold
            if result.confidence >= confidence_threshold:
                print(f"    🎯 Reached confidence threshold! Stopping here.")
                break

        except Exception as e:
            print(f"    ❌ Error: {e}")

    if best_result:
        print(f"\n🏆 Best result: {best_result.source}")
        print(f"   Confidence: {best_result.confidence:.1f}%")
        print(f"   Emails: {len(best_result.emails)}")
        print(f"   Social Profiles: {len(best_result.social_profiles)}")
    else:
        print(f"\n❌ No successful results found")


if __name__ == "__main__":
    asyncio.run(experiment_with_components())
