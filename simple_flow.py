#!/usr/bin/env python3
"""
The simplest possible approach using your existing Flow system
"""

import asyncio
from core.models import Person
from core.flow.flow import Flow


async def simple_social_discovery():
    """Use your existing Flow system directly"""

    # Create person
    person = Person(name="Elon Musk", company="Tesla", linkedin_url="")

    # Use your existing Flow system directly
    flow = (
        Flow("social_discovery")
        .search_with("google", query="{name} {company} social media", max_results=10)
        .scrape_with(["linkedin_html"])
        .validate_with(["deduplicator"])
    )

    # Execute and print results
    result = await flow.execute(person)

    print("📊 RESULTS:")
    print(f"Emails: {len(result.emails)}")
    print(f"Social Profiles: {len(result.social_profiles)}")
    print(f"Websites: {len(result.websites)}")
    print(f"Confidence: {result.confidence:.1f}%")

    # Print details
    for profile in result.social_profiles:
        print(f"{profile.platform}: @{profile.handle}")

    for email in result.emails:
        print(f"Email: {email.email}")

    for website in result.websites:
        print(f"Website: {website}")


if __name__ == "__main__":
    asyncio.run(simple_social_discovery())
