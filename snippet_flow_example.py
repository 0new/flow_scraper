"""
Example Flow: Using Google Search Snippets for Intelligent Validation

This script demonstrates a simple but powerful flow:
1. Defines a target person.
2. Uses the Flow system to perform a Google search with snippets.
3. Uses the `ContextualLLMValidator` with a CUSTOM prompt to analyze the URLs and snippets.
4. Prints the high-confidence social media profiles validated by the LLM.
"""

import asyncio
import logging
from dotenv import load_dotenv

from core.models import Person
from core.flow.flow import Flow
from core.registry import registry
from core.validators.social_profile_validator import ContextualLLMValidator
from storage.database import Database

# Configure logging
# logging.basicConfig(
#     level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s"
# )

# Load .env file for API keys
load_dotenv()


# --- OPTIMIZED PROMPT FOR BETTER RETRIEVAL ---
# This prompt is designed to improve social media profile discovery and validation
# by providing clear instructions and context for better accuracy.
OPTIMIZED_PROMPT = """
You are an expert data enrichment specialist. Your task is to analyze search results and identify social media profiles that belong to a specific person.

**TARGET PERSON:**
- Name: {name}
- Company: {company}
- Title: {title}
- Location: {location}

**SEARCH RESULTS TO ANALYZE:**
{search_results}

**INSTRUCTIONS:**
1. Focus ONLY on actual social media profile URLs (not content URLs like posts, reels, hashtags, or pages)
2. Valid profile URLs include:
   - X (formerly Twitter): x.com/username or twitter.com/username
   - Instagram: instagram.com/username (NOT posts, reels, or stories)
   - GitHub: github.com/username
   - LinkedIn: linkedin.com/in/username
3. For each profile, determine if it's a STRONG MATCH for the target person
4. Consider name variations, company mentions, professional context, and location clues
5. Be conservative - only include profiles you're highly confident about

**OUTPUT FORMAT:**
Respond with a JSON object containing a "matches" array. Each match must have:
- "url": (string) the complete profile URL
- "is_match": (boolean) true if you're highly certain it's the correct person
- "confidence": (number) your confidence from 0 to 100
- "reasoning": (string) detailed explanation of why this is/isn't a match
- "platform": (string) the social media platform (x, instagram, github, linkedin)
- "handle": (string) the username/handle extracted from the URL

**QUALITY CRITERIA:**
- Only include profiles with confidence >= 70
- Reject hashtag URLs, post URLs, or any non-profile content
- Look for professional context, company mentions, or clear name matches
- Consider that people may use variations of their name or company

**EXAMPLE OF GOOD MATCH:**
- Person: "John Smith" at "TechCorp"
- URL: "https://x.com/johnsmith_tech"
- Snippet: "John Smith (@johnsmith_tech) | X. Software Engineer at @TechCorp..."
- This would be included with high confidence

**EXAMPLE OF BAD MATCH:**
- Person: "John Smith" at "TechCorp"  
- URL: "https://x.com/hashtag/techcorp"
- Snippet: "Latest tweets about #TechCorp..."
- This would be rejected (hashtag URL, not a profile)

Now analyze the provided search results and generate your JSON response.
"""


async def main():
    print("=" * 60)
    print("Optimized Social Media Profile Retrieval Flow")
    print("=" * 60)

    # Initialize database (using single shared database)
    db = Database("enrichment.db")
    await db.init()
    print("Database initialized: enrichment.db\n")

    # 1. Register the validator, passing our optimized prompt template to it
    custom_validator = ContextualLLMValidator(prompt_template=OPTIMIZED_PROMPT)
    registry.register_validator("custom_llm_validator", custom_validator)
    logging.info("Registered validator with an optimized prompt template.")

    # 2. Define the target person
    # person = Person(
    #     linkedin_url="",
    #     name="Kushal lodha",
    #     # company="KAGR",
    #     # title="Application Developer",
    #     # location="Bengaluru, Karnataka, India",
    # )

    person = Person(
        linkedin_url="",
        name="Ayush Singh",
        company="second brain labs",
        # title="Software engineer",
        location="India",
    )
    # person = Person(
    #     linkedin_url="",
    #     name="Shubham Kumar",
    #     company="Second brain labs",
    #     title="Application Developer",
    #     location="Bengaluru, Karnataka, India",
    # )

    logging.info(f"Target Person: {person.name} at {person.company} {person.location}")

    # 3. Define the Flow
    flow = (
        Flow(name="optimized_snippet_validation")
        .search_with(
            "google",
            query_template='"{name}" "{company}" "{title}" x.com ',
            max_results=8,
        )
        .search_with(
            "google",
            query_template='"{name}" "{company}" "{title}" instagram ',
            max_results=8,
        )
        .validate_with(["custom_llm_validator"])  # Use our optimized validator
    )
    logging.info("Flow defined to use the optimized LLM validator.")

    # 4. Execute the Flow
    print("\n" + "-" * 60)
    logging.info("Executing flow...")
    result = await flow.execute(person)
    print("-" * 60 + "\n")

    # 5. Display the results
    print("=" * 60)
    print("Optimized Flow Complete: High-Quality Social Profiles Found")
    print("=" * 60)

    # Display all retrieved URLs from search results
    print("\nALL RETRIEVED URLs FROM SEARCH:")
    print("-" * 40)

    # Get search results from the flow execution
    search_results = result.raw_data.get("search_results", [])
    search_results_with_snippets = result.raw_data.get(
        "search_results_with_snippets", []
    )

    total_urls = 0
    if search_results_with_snippets:
        # Use snippets data if available (more detailed)
        total_urls = len(search_results_with_snippets)
        for i, item in enumerate(search_results_with_snippets, 1):
            url = item.get("url", "N/A")
            snippet = item.get("snippet", "N/A")
            print(f"\n  #{i} Retrieved URL:")
            print(f"    URL:     {url}")
            print(f"    Snippet: {snippet[:100]}{'...' if len(snippet) > 100 else ''}")
    elif search_results:
        # Fallback to basic URL list
        total_urls = len(search_results)
        for i, url in enumerate(search_results, 1):
            print(f"\n  #{i} Retrieved URL:")
            print(f"    URL:     {url}")
    else:
        print("  No search results available in raw_data")

    print(f"\nTotal URLs Retrieved: {total_urls}")

    print("\n" + "=" * 60)
    print("VALIDATED SOCIAL MEDIA PROFILES:")
    print("=" * 60)

    if result.social_profiles:
        for i, profile in enumerate(result.social_profiles, 1):
            print(f"\n  #{i} Validated Profile:")
            print(f"    Platform:   {profile.platform}")
            print(f"    Handle:     @{profile.handle}")
            print(f"    URL:        {profile.url}")
            print(f"    Confidence: {profile.confidence:.1f}%")
            print(f"    Reasoning:  {profile.metadata.get('llm_reasoning')}")
            print(f"    Snippet:    '{profile.metadata.get('snippet', 'N/A').strip()}'")

        print(f"\nTotal Validated Profiles: {len(result.social_profiles)}")
    else:
        print("No social media profiles could be confidently matched by the LLM.")
        print(f"\nTotal Validated Profiles: 0")

    # Export search results and validated profiles to JSON
    print("\n" + "=" * 60)
    print("EXPORTING SEARCH RESULTS TO JSON:")
    print("=" * 60)
    try:
        import json
        import re
        from pathlib import Path
        
        # Create json_data directory if it doesn't exist
        json_dir = Path("json_data")
        json_dir.mkdir(exist_ok=True)
        
        # Clean name and company for filename
        clean_name = re.sub(r'[^\w\s-]', '', person.name).strip().replace(' ', '_')
        clean_company = re.sub(r'[^\w\s-]', '', person.company or 'unknown').strip().replace(' ', '_')
        filename = json_dir / f"{clean_name}_{clean_company}_search_results.json"
        
        # Prepare export data
        export_data = {
            "person": {
                "name": person.name,
                "company": person.company,
                "title": person.title,
                "location": person.location,
                "linkedin_url": person.linkedin_url,
            },
            "search_metadata": {
                "total_urls_retrieved": total_urls,
                "total_validated_profiles": len(result.social_profiles),
                "execution_time": result.execution_time,
                "confidence": result.confidence,
            },
            "all_search_results": search_results_with_snippets or search_results,
            "validated_profiles": [
                {
                    "platform": profile.platform,
                    "handle": profile.handle,
                    "url": profile.url,
                    "confidence": profile.confidence,
                    "reasoning": profile.metadata.get('llm_reasoning'),
                    "snippet": profile.metadata.get('snippet', 'N/A'),
                }
                for profile in result.social_profiles
            ],
            "raw_data": result.raw_data,
        }
        
        # Save to file
        with open(filename, "w") as f:
            json.dump(export_data, f, indent=2, default=str)
        print(f"  Search results and validated profiles exported to: {filename}")
        
    except Exception as e:
        print(f"  Error exporting data: {e}")
        import traceback
        traceback.print_exc()

    # Save to database
    print("\n" + "=" * 60)
    print("Saving to database...")
    try:
        # Generate a unique person ID based on name and company
        import hashlib

        # Use LinkedIn URL if available, otherwise name+company
        if person.linkedin_url:
            person_id = hashlib.md5(person.linkedin_url.encode()).hexdigest()
        else:
            person_id = hashlib.md5(
                f"{person.name}_{person.company}".encode()
            ).hexdigest()

        person.id = person_id

        # Upsert person (insert or update)
        await db.upsert_person(person)
        print(f"  Person record upserted: {person.name or 'N/A'}")

        # Save enrichment log
        await db.save_enrichment_log(
            person_id=person_id,
            provider_name="google_search_llm_validator",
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
        print(f"  Social profiles: {len(result.social_profiles)}")

    except Exception as e:
        print(f"Error saving to database: {e}")
        import traceback

        traceback.print_exc()

    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
