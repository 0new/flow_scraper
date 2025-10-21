import asyncio
import json
from pathlib import Path
from typing import Dict, Any

from core.models import Person
from core.flow.flow import Flow
from core.registry import registry
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper
from storage.database import Database


async def test_flow_with_validators():
    """Test the scraper with Flow system including validators."""
    print("\n" + "=" * 60)
    print("TEST 3: LinkedIn HTML Scraper + Flow + Validators")
    print("=" * 60)

    # Initialize database (using single shared database)
    db = Database("enrichment.db")
    await db.init()
    print("Database initialized: enrichment.db")

    # Register the scraper
    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())

    # Register mock validators (since actual validators may not be available)
    try:
        from core.validators.email_syntax import EmailSyntaxValidator
        from core.validators.deduplicator import DeduplicatorValidator

        registry.register_validator("email_syntax", EmailSyntaxValidator())
        registry.register_validator("deduplicator", DeduplicatorValidator())
        print("Using actual validators")
    except ImportError:
        print("Using mock validators (actual validators not available)")
        exit()

    # Context with HTML file
    html_file = [
        "/home/ab/linkedin_automation/flow_scraper/data/(15) Ayush Singh ｜ LinkedIn (10_14_2025 9：49：58 AM).html",
        "/home/ab/linkedin_automation/flow_scraper/data/(15) Kushal Lodha ｜ LinkedIn (10_14_2025 9：50：29 AM).html",
        "/home/ab/linkedin_automation/flow_scraper/data/(15) Shubham Kumar ｜ LinkedIn (10_15_2025 1：12：00 PM).html",
    ][1]

    if not Path(html_file).exists():
        print(f"HTML file not found: {html_file}")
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
        linkedin_url="",
        name="",
        company="",
        title="",
    )

    # Context with HTML file

    if not Path(html_file).exists():
        print(f"HTML file not found: {html_file}")
        print(
            "Please update the html_file path in this script to point to your LinkedIn HTML file"
        )
        return

    print(f"Flow: {flow.name}")
    print(f"Scrapers: {flow._scrapers}")
    print(f"Validators: {flow._validators}")
    print(f"Person: {person.name}")
    print(f"HTML File: {html_file}")
    print("\n⏳ Running Flow with validation...")

    try:
        result = await flow.execute(person)

        print(f"\nVALIDATED RESULTS:")
        print(f"  Execution Time: {result.execution_time:.2f}s")
        print(f"  Overall Confidence: {result.confidence:.1f}%")
        print(f"  Emails Found: {len(result.emails)}")
        print(f"  Social Profiles: {len(result.social_profiles)}")
        print(f"  Websites: {len(result.websites)}")
        print(f"  Source: {result.source}")

        if result.error:
            print(f"  Error: {result.error}")
            return

        print(f"\nFlow with validation test completed successfully!")
        # Display profile summary from raw data
        if result.raw_data:
            print(f"\nPROFILE SUMMARY:")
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
        print(f"\nCOMPLETE RAW DATA ANALYSIS:")
        print(f"  Raw data keys: {list(result.raw_data.keys())}")
        print(f"  Total raw data entries: {len(result.raw_data)}")

        # Show detailed breakdown of each raw data section
        for key, value in result.raw_data.items():
            if isinstance(value, list):
                print(f"  {key}: {len(value)} items")
                if value and len(value) > 0:
                    print(
                        f"    Sample: {value[0] if len(str(value[0])) < 100 else str(value[0])[:100] + '...'}"
                    )
            elif isinstance(value, dict):
                print(f"  {key}: {len(value)} keys")
                if value:
                    sample_keys = list(value.keys())[:3]
                    print(f"    Keys: {sample_keys}")
            else:
                print(
                    f"  {key}: {type(value).__name__} = {str(value)[:100]}{'...' if len(str(value)) > 100 else ''}"
                )

        # Export complete raw data to JSON
        print(f"\nEXPORTING COMPLETE RAW DATA TO JSON:")
        try:
            import json
            import re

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

            # Create dynamic filename: name_company_profile.json
            name = result.raw_data.get("full_name", "unknown")
            # Get company from first experience or person object
            company = ""
            if (
                result.raw_data.get("experience")
                and len(result.raw_data["experience"]) > 0
            ):
                company = result.raw_data["experience"][0].get("company_name", "")
            if not company and person.company:
                company = person.company
            if not company:
                company = "unknown"

            # Clean name and company for filename (remove special chars, spaces to underscores)
            clean_name = re.sub(r"[^\w\s-]", "", name).strip().replace(" ", "_")
            clean_company = re.sub(r"[^\w\s-]", "", company).strip().replace(" ", "_")

            # Create json_data directory if it doesn't exist
            json_dir = Path("json_data")
            json_dir.mkdir(exist_ok=True)

            filename = json_dir / f"{clean_name}_{clean_company}_profile.json"

            # Save to file
            with open(filename, "w") as f:
                json.dump(raw_data_json, f, indent=2, default=str)
            print(f"  Raw data exported to: {filename}")

            # Show a sample of the JSON structure
            print(f"\nJSON STRUCTURE SAMPLE:")
            sample_json = {k: v for k, v in list(raw_data_json.items())[:3]}
            print(json.dumps(sample_json, indent=2, default=str)[:500] + "...")

        except Exception as e:
            print(f"  Error exporting raw data: {e}")

        # Save to database
        print(f"\nSaving to database...")
        try:
            # Generate a unique person ID based on actual profile data
            import hashlib

            # Get name from raw data if person.name is empty
            actual_name = person.name or result.raw_data.get("full_name", "")
            actual_company = person.company or ""

            # Create person ID from LinkedIn URL or name+company
            if person.linkedin_url:
                person_id = hashlib.md5(person.linkedin_url.encode()).hexdigest()
            else:
                person_id = hashlib.md5(
                    f"{actual_name}_{actual_company}".encode()
                ).hexdigest()

            person.id = person_id

            # Update person with scraped data if fields are empty
            if not person.name and result.raw_data.get("full_name"):
                person.name = result.raw_data["full_name"]
            if not person.title and result.raw_data.get("headline"):
                person.title = result.raw_data["headline"]
            if not person.location and result.raw_data.get("location"):
                person.location = result.raw_data["location"]

            # Upsert person (insert or update)
            await db.upsert_person(person)
            print(f"  Person record upserted: {person.name or 'N/A'}")

            # Save enrichment log
            await db.save_enrichment_log(
                person_id=person_id,
                provider_name="linkedin_html_scraper",
                result=result,
            )
            print(f"  Enrichment log saved")

            # Save enriched data (with upsert logic for duplicates)
            from core.models import AggregatedResult

            aggregated = AggregatedResult(
                person=person,
                emails=result.emails,
                social_profiles=result.social_profiles,
                websites=result.websites,
            )
            await db.save_aggregated_result(aggregated)

            print(f"  Data saved to database: enrichment.db")
            print(f"  Person ID: {person_id}")
            print(
                f"  Emails: {len(result.emails)}, Social Profiles: {len(result.social_profiles)}"
            )

        except Exception as e:
            print(f"  Error saving to database: {e}")
            import traceback

            traceback.print_exc()

        print(f"\nStandalone test completed successfully!")

    except Exception as e:
        print(f"Error during standalone test: {e}")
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

    print("\nNext Steps:")
    print("1. Update the html_file path in this script to your actual file")
    print("2. Run: python examples/test_linkedin_html_scraper.py")
    print("3. Use the scraper in your own flows:")
    print("   flow = Flow().scrape_with(['linkedin_html'])")
    print("   result = await flow.execute(person, {'html_file': 'path.html'})")


if __name__ == "__main__":
    asyncio.run(main())
