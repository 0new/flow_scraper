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
   - Twitter/X: twitter.com/username or x.com/username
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
- "platform": (string) the social media platform (twitter, instagram, github, linkedin)
- "handle": (string) the username/handle extracted from the URL

**QUALITY CRITERIA:**
- Only include profiles with confidence >= 70
- Reject hashtag URLs, post URLs, or any non-profile content
- Look for professional context, company mentions, or clear name matches
- Consider that people may use variations of their name or company

**EXAMPLE OF GOOD MATCH:**
- Person: "John Smith" at "TechCorp"
- URL: "https://twitter.com/johnsmith_tech"
- Snippet: "John Smith (@johnsmith_tech) | Twitter. Software Engineer at @TechCorp..."
- This would be included with high confidence

**EXAMPLE OF BAD MATCH:**
- Person: "John Smith" at "TechCorp"  
- URL: "https://twitter.com/hashtag/techcorp"
- Snippet: "Latest tweets about #TechCorp..."
- This would be rejected (hashtag URL, not a profile)

Now analyze the provided search results and generate your JSON response.
"""


async def main():
    print("=" * 60)
    print("🚀 Optimized Social Media Profile Retrieval Flow")
    print("=" * 60)

    # 1. Register the validator, passing our optimized prompt template to it
    custom_validator = ContextualLLMValidator(prompt_template=OPTIMIZED_PROMPT)
    registry.register_validator("custom_llm_validator", custom_validator)
    logging.info("Registered validator with an optimized prompt template.")

    # 2. Define the target person
    person = Person(
        linkedin_url="",
        name="Shubham Kumar",
        company="Second brain labs",
        title="Co-Founder",
        location="India",
    )
    # person = Person(
    #     linkedin_url="",
    #     name="Shubham Kumar",
    #     company="Second brain labs",
    #     title="Application Developer",
    #     location="Bengaluru, Karnataka, India",
    # )
    logging.info(f"Target Person: {person.name} at {person.company}")

    # 3. Define the Flow
    flow = (
        Flow(name="optimized_snippet_validation")
        .search_with(
            "google",
            query_template='"{name}" "{company}"  x  profile',
            max_results=8,
        )
        .search_with(
            "google",
            query_template='"{name}" "{company}"  instagram  profile',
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
    print("✅ Optimized Flow Complete: High-Quality Social Profiles Found")
    print("=" * 60)

    # Display all retrieved URLs from search results
    print("\n🔍 ALL RETRIEVED URLs FROM SEARCH:")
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

    print(f"\n📊 Total URLs Retrieved: {total_urls}")

    print("\n" + "=" * 60)
    print("🎯 VALIDATED SOCIAL MEDIA PROFILES:")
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

        print(f"\n📊 Total Validated Profiles: {len(result.social_profiles)}")
    else:
        print("ℹ️ No social media profiles could be confidently matched by the LLM.")
        print(f"\n📊 Total Validated Profiles: 0")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
