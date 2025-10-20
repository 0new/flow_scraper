#!/usr/bin/env python3
"""
LinkedIn HTML Scraper Flow Example

This script demonstrates how to use the LinkedIn HTML scraper with the Flow system
for comprehensive profile extraction and validation.

Manual Test Commands:
    # Test standalone usage
    python -c "
    import asyncio
    from core.models import Person
    from scrapers.linkedin_html_scraper import LinkedInHTMLScraper

    async def test():
        scraper = LinkedInHTMLScraper()
        person = Person(linkedin_url='test', name='Test')
        result = await scraper.scrape(person, {
            'html_file': '/mnt/c/Users/ABHISHEK/Downloads/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html'
        })
        print(f'Emails: {len(result.emails)}')
        print(f'Social Profiles: {len(result.social_profiles)}')
        print(f'Confidence: {result.confidence}')
        print(f'Raw data keys: {list(result.raw_data.keys())}')

    asyncio.run(test())
    "

    # Test with Flow example
    python examples/test_linkedin_html_scraper.py
"""

import asyncio
import json
from pathlib import Path
from typing import Dict, Any

from core.models import Person
from core.flow.flow import Flow
from core.registry import registry
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper


async def test_standalone_scraper():
    """Test the scraper directly without Flow system."""
    print("\n" + "=" * 60)
    print("TEST 1: Standalone LinkedIn HTML Scraper")
    print("=" * 60)

    # Initialize scraper
    scraper = LinkedInHTMLScraper()

    # Create test person
    person = Person(
        linkedin_url="https://linkedin.com/in/test",
        name="Test Person",
        company="Test Company",
        title="Software Engineer",
    )

    # Test with HTML file path
    html_file = "/mnt/c/Users/ABHISHEK/Downloads/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html"

    if not Path(html_file).exists():
        print(f"❌ HTML file not found: {html_file}")
        print(
            "Please update the html_file path in this script to point to your LinkedIn HTML file"
        )
        return

    context = {"html_file": html_file}

    print(f"Person: {person.name}")
    print(f"HTML File: {html_file}")
    print(f"Mode: detailed extraction")
    print("\n⏳ Running scraper...")

    try:
        # Create EnrichmentResult with context data
        from core.models import EnrichmentResult

        result = EnrichmentResult(source="test")
        result.raw_data.update(context)
        result = await scraper.scrape(person, result)

        print(f"\n📊 EXTRACTION RESULTS:")
        print(f"  Execution Time: {result.execution_time:.2f}s")
        print(f"  Overall Confidence: {result.confidence:.1f}%")
        print(f"  Emails Found: {len(result.emails)}")
        print(f"  Social Profiles: {len(result.social_profiles)}")
        print(f"  Websites: {len(result.websites)}")

        if result.error:
            print(f"  ❌ Error: {result.error}")
            return

        # Display emails
        if result.emails:
            print(f"\n📧 EMAILS:")
            for i, email in enumerate(result.emails, 1):
                print(f"  {i}. {email.email} (confidence: {email.confidence:.0f}%)")
        else:
            print(f"\n📧 No emails found")

        # Display social profiles
        if result.social_profiles:
            print(f"\n🐦 SOCIAL PROFILES:")
            for i, profile in enumerate(result.social_profiles, 1):
                print(
                    f"  {i}. {profile.platform}: @{profile.handle} (confidence: {profile.confidence:.0f}%)"
                )
                if profile.url:
                    print(f"     URL: {profile.url}")
        else:
            print(f"\n🐦 No social profiles found")

        # Display websites
        if result.websites:
            print(f"\n🌐 WEBSITES:")
            for i, website in enumerate(result.websites, 1):
                print(f"  {i}. {website}")
        else:
            print(f"\n🌐 No websites found")

        # Display profile summary from raw data
        if result.raw_data:
            print(f"\n📋 PROFILE SUMMARY:")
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
                for i, exp in enumerate(raw["experience"][:3], 1):  # Show first 3
                    print(
                        f"    {i}. {exp.get('title', 'N/A')} at {exp.get('company_name', 'N/A')}"
                    )

            if raw.get("education"):
                print(f"  Education: {len(raw['education'])} entries")
                for i, edu in enumerate(raw["education"][:2], 1):  # Show first 2
                    print(f"    {i}. {edu.get('school', 'N/A')}")

            if raw.get("skills"):
                print(f"  Skills: {len(raw['skills'])} skills")
                skill_names = [skill.get("name", "N/A") for skill in raw["skills"][:5]]
                print(f"    Top skills: {', '.join(skill_names)}")

        # Display complete raw data structure
        print(f"\n🔍 COMPLETE RAW DATA ANALYSIS:")
        print(f"  Raw data keys: {list(result.raw_data.keys())}")
        print(f"  Total raw data entries: {len(result.raw_data)}")

        # Show detailed breakdown of each raw data section
        for key, value in result.raw_data.items():
            if isinstance(value, list):
                print(f"  📋 {key}: {len(value)} items")
                if value and len(value) > 0:
                    print(
                        f"    Sample: {value[0] if len(str(value[0])) < 100 else str(value[0])[:100] + '...'}"
                    )
            elif isinstance(value, dict):
                print(f"  📋 {key}: {len(value)} keys")
                if value:
                    sample_keys = list(value.keys())[:3]
                    print(f"    Keys: {sample_keys}")
            else:
                print(
                    f"  📋 {key}: {type(value).__name__} = {str(value)[:100]}{'...' if len(str(value)) > 100 else ''}"
                )

        # Export complete raw data to JSON
        print(f"\n📄 EXPORTING COMPLETE RAW DATA TO JSON:")
        try:
            import json

            # Convert to JSON-serializable format
            raw_data_json = {}
            for key, value in result.raw_data.items():
                if hasattr(value, "__dict__"):
                    # Convert dataclass objects to dict
                    raw_data_json[key] = (
                        value.__dict__ if hasattr(value, "__dict__") else str(value)
                    )
                elif isinstance(value, list):
                    # Convert list items
                    raw_data_json[key] = []
                    for item in value:
                        if hasattr(item, "__dict__"):
                            raw_data_json[key].append(item.__dict__)
                        else:
                            raw_data_json[key].append(item)
                else:
                    raw_data_json[key] = value

            # Save to file
            with open("linkedin_scraper_raw_data.json", "w") as f:
                json.dump(raw_data_json, f, indent=2, default=str)
            print(f"  ✅ Raw data exported to: linkedin_scraper_raw_data.json")

            # Show a sample of the JSON structure
            print(f"\n📋 JSON STRUCTURE SAMPLE:")
            sample_json = {k: v for k, v in list(raw_data_json.items())[:3]}
            print(json.dumps(sample_json, indent=2, default=str)[:500] + "...")

        except Exception as e:
            print(f"  ❌ Error exporting raw data: {e}")

        print(f"\n✅ Standalone test completed successfully!")

    except Exception as e:
        print(f"❌ Error during standalone test: {e}")
        import traceback

        traceback.print_exc()


async def test_flow_with_scraper():
    """Test the scraper integrated with Flow system."""
    print("\n" + "=" * 60)
    print("TEST 2: LinkedIn HTML Scraper with Flow System")
    print("=" * 60)

    # Register the scraper
    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())

    # Context with HTML file
    html_file = "/mnt/c/Users/ABHISHEK/Downloads/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html"

    if not Path(html_file).exists():
        print(f"❌ HTML file not found: {html_file}")
        print(
            "Please update the html_file path in this script to point to your LinkedIn HTML file"
        )
        return

    # Create a simple flow with just the scraper and initial context
    context = {"html_file": html_file}
    flow = Flow(name="linkedin_html_test", initial_context=context)
    flow.scrape_with(["linkedin_html"])

    # Create test person
    person = Person(
        linkedin_url="https://linkedin.com/in/test",
        name="Test Person",
        company="Test Company",
        title="Software Engineer",
    )

    # Context with HTML file
    html_file = "/mnt/c/Users/ABHISHEK/Downloads/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html"

    if not Path(html_file).exists():
        print(f"❌ HTML file not found: {html_file}")
        print(
            "Please update the html_file path in this script to point to your LinkedIn HTML file"
        )
        return

    context = {"html_file": html_file}

    print(f"Flow: {flow.name}")
    print(f"Scrapers: {flow._scrapers}")
    print(f"Person: {person.name}")
    print(f"HTML File: {html_file}")
    print("\n⏳ Running Flow...")

    try:
        result = await flow.execute(person)

        print(f"\n📊 FLOW RESULTS:")
        print(f"  Execution Time: {result.execution_time:.2f}s")
        print(f"  Overall Confidence: {result.confidence:.1f}%")
        print(f"  Emails Found: {len(result.emails)}")
        print(f"  Social Profiles: {len(result.social_profiles)}")
        print(f"  Websites: {len(result.websites)}")
        print(f"  Source: {result.source}")

        if result.error:
            print(f"  ❌ Error: {result.error}")
            return

        # Display results
        if result.emails:
            print(f"\n📧 EMAILS:")
            for i, email in enumerate(result.emails, 1):
                print(f"  {i}. {email.email} (confidence: {email.confidence:.0f}%)")

        if result.social_profiles:
            print(f"\n🐦 SOCIAL PROFILES:")
            for i, profile in enumerate(result.social_profiles, 1):
                print(
                    f"  {i}. {profile.platform}: @{profile.handle} (confidence: {profile.confidence:.0f}%)"
                )

        if result.websites:
            print(f"\n🌐 WEBSITES:")
            for i, website in enumerate(result.websites, 1):
                print(f"  {i}. {website}")

        print(f"\n✅ Flow test completed successfully!")

    except Exception as e:
        print(f"❌ Error during Flow test: {e}")
        import traceback

        traceback.print_exc()


async def test_flow_with_validators():
    """Test the scraper with Flow system including validators."""
    print("\n" + "=" * 60)
    print("TEST 3: LinkedIn HTML Scraper + Flow + Validators")
    print("=" * 60)

    # Register the scraper
    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())

    # Register mock validators (since actual validators may not be available)
    try:
        from core.validators.email_syntax import EmailSyntaxValidator
        from core.validators.deduplicator import DeduplicatorValidator

        registry.register_validator("email_syntax", EmailSyntaxValidator())
        registry.register_validator("deduplicator", DeduplicatorValidator())
        print("✅ Using actual validators")
    except ImportError:
        print("⚠️  Using mock validators (actual validators not available)")

        # Mock validators for demonstration
        class MockValidator:
            name = "mock_validator"

            def can_validate(self, result):
                return True

            async def validate(self, result):
                print(f"    Mock validator processing {len(result.emails)} emails...")
                return result

        registry.register_validator("email_syntax", MockValidator())
        registry.register_validator("deduplicator", MockValidator())

    # Context with HTML file
    html_file = "/mnt/c/Users/ABHISHEK/Downloads/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html"

    if not Path(html_file).exists():
        print(f"❌ HTML file not found: {html_file}")
        print(
            "Please update the html_file path in this script to point to your LinkedIn HTML file"
        )
        return

    # Create flow with scraper and validators
    context = {"html_file": html_file}
    flow = Flow(name="linkedin_html_with_validation", initial_context=context)
    flow.scrape_with(["linkedin_html"])
    flow.validate_with(["email_syntax", "deduplicator"])

    # Create test person
    person = Person(
        linkedin_url="https://linkedin.com/in/test",
        name="Test Person",
        company="Test Company",
        title="Software Engineer",
    )

    # Context with HTML file
    html_file = "/mnt/c/Users/ABHISHEK/Downloads/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html"

    if not Path(html_file).exists():
        print(f"❌ HTML file not found: {html_file}")
        print(
            "Please update the html_file path in this script to point to your LinkedIn HTML file"
        )
        return

    context = {"html_file": html_file}

    print(f"Flow: {flow.name}")
    print(f"Scrapers: {flow._scrapers}")
    print(f"Validators: {flow._validators}")
    print(f"Person: {person.name}")
    print(f"HTML File: {html_file}")
    print("\n⏳ Running Flow with validation...")

    try:
        result = await flow.execute(person)

        print(f"\n📊 VALIDATED RESULTS:")
        print(f"  Execution Time: {result.execution_time:.2f}s")
        print(f"  Overall Confidence: {result.confidence:.1f}%")
        print(f"  Emails Found: {len(result.emails)}")
        print(f"  Social Profiles: {len(result.social_profiles)}")
        print(f"  Websites: {len(result.websites)}")
        print(f"  Source: {result.source}")

        if result.error:
            print(f"  ❌ Error: {result.error}")
            return

        print(f"\n✅ Flow with validation test completed successfully!")
        # Display profile summary from raw data
        if result.raw_data:
            print(f"\n📋 PROFILE SUMMARY:")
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
                for i, exp in enumerate(raw["experience"][:3], 1):  # Show first 3
                    print(
                        f"    {i}. {exp.get('title', 'N/A')} at {exp.get('company_name', 'N/A')}"
                    )

            if raw.get("education"):
                print(f"  Education: {len(raw['education'])} entries")
                for i, edu in enumerate(raw["education"][:2], 1):  # Show first 2
                    print(f"    {i}. {edu.get('school', 'N/A')}")

            if raw.get("skills"):
                print(f"  Skills: {len(raw['skills'])} skills")
                skill_names = [skill.get("name", "N/A") for skill in raw["skills"][:5]]
                print(f"    Top skills: {', '.join(skill_names)}")

        # Display complete raw data structure
        print(f"\n🔍 COMPLETE RAW DATA ANALYSIS:")
        print(f"  Raw data keys: {list(result.raw_data.keys())}")
        print(f"  Total raw data entries: {len(result.raw_data)}")

        # Show detailed breakdown of each raw data section
        for key, value in result.raw_data.items():
            if isinstance(value, list):
                print(f"  📋 {key}: {len(value)} items")
                if value and len(value) > 0:
                    print(
                        f"    Sample: {value[0] if len(str(value[0])) < 100 else str(value[0])[:100] + '...'}"
                    )
            elif isinstance(value, dict):
                print(f"  📋 {key}: {len(value)} keys")
                if value:
                    sample_keys = list(value.keys())[:3]
                    print(f"    Keys: {sample_keys}")
            else:
                print(
                    f"  📋 {key}: {type(value).__name__} = {str(value)[:100]}{'...' if len(str(value)) > 100 else ''}"
                )

        # Export complete raw data to JSON
        print(f"\n📄 EXPORTING COMPLETE RAW DATA TO JSON:")
        try:
            import json

            # Convert to JSON-serializable format
            raw_data_json = {}
            for key, value in result.raw_data.items():
                if hasattr(value, "__dict__"):
                    # Convert dataclass objects to dict
                    raw_data_json[key] = (
                        value.__dict__ if hasattr(value, "__dict__") else str(value)
                    )
                elif isinstance(value, list):
                    # Convert list items
                    raw_data_json[key] = []
                    for item in value:
                        if hasattr(item, "__dict__"):
                            raw_data_json[key].append(item.__dict__)
                        else:
                            raw_data_json[key].append(item)
                else:
                    raw_data_json[key] = value

            # Save to file
            with open("linkedin_scraper_raw_data.json", "w") as f:
                json.dump(raw_data_json, f, indent=2, default=str)
            print(f"  ✅ Raw data exported to: linkedin_scraper_raw_data.json")

            # Show a sample of the JSON structure
            print(f"\n📋 JSON STRUCTURE SAMPLE:")
            sample_json = {k: v for k, v in list(raw_data_json.items())[:3]}
            print(json.dumps(sample_json, indent=2, default=str)[:500] + "...")

        except Exception as e:
            print(f"  ❌ Error exporting raw data: {e}")

        print(f"\n✅ Standalone test completed successfully!")

    except Exception as e:
        print(f"❌ Error during standalone test: {e}")
        import traceback

        traceback.print_exc()


async def main():
    """Run all test examples."""
    print("LinkedIn HTML Scraper Flow Examples")
    print("=" * 60)
    print("This script demonstrates the LinkedIn HTML scraper integration")
    print("with the Flow system for comprehensive profile extraction.")
    print("\nMake sure to update the html_file path in this script")
    print("to point to your actual LinkedIn HTML file before running.")

    # Run all tests
    # await test_standalone_scraper()
    # await test_flow_with_scraper()
    await test_flow_with_validators()

    print("\n" + "=" * 60)
    print("All tests completed!")
    print("=" * 60)

    print("\n💡 Next Steps:")
    print("1. Update the html_file path in this script to your actual file")
    print("2. Run: python examples/test_linkedin_html_scraper.py")
    print("3. Use the scraper in your own flows:")
    print("   flow = Flow().scrape_with(['linkedin_html'])")
    print("   result = await flow.execute(person, {'html_file': 'path.html'})")


if __name__ == "__main__":
    asyncio.run(main())
