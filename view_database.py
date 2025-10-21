#!/usr/bin/env python3
"""
Script to view and query data from the enrichment databases
"""

import asyncio
import json
from storage.database import Database


async def view_enrichment_db():
    """View data from enrichment database"""
    print("\n" + "=" * 80)
    print("ENRICHMENT DATABASE (enrichment.db)")
    print("=" * 80)
    
    db = Database("enrichment.db")
    await db.init()
    
    # Get all aggregated results
    results = await db.get_aggregated_results()
    
    if not results:
        print("\nNo data found in database.")
        return
    
    print(f"\nTotal persons enriched: {len(results)}\n")
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. Person: {result.person.name or 'N/A'}")
        print(f"   Company: {result.person.company or 'N/A'}")
        print(f"   Title: {result.person.title or 'N/A'}")
        print(f"   LinkedIn: {result.person.linkedin_url or 'N/A'}")
        
        if result.emails:
            print(f"\n   Emails ({len(result.emails)}):")
            for email in result.emails:
                print(f"     - {email.email}")
                print(f"       Confidence: {email.confidence:.1f}%, Source: {email.source}")
        
        if result.social_profiles:
            print(f"\n   Social Profiles ({len(result.social_profiles)}):")
            for profile in result.social_profiles:
                print(f"     - {profile.platform}: @{profile.handle}")
                print(f"       Confidence: {profile.confidence:.1f}%, Source: {profile.source}")
                if profile.url:
                    print(f"       URL: {profile.url}")
                if profile.metadata and profile.metadata.get('llm_reasoning'):
                    reasoning = profile.metadata['llm_reasoning']
                    print(f"       Reasoning: {reasoning[:80]}...")
        
        if result.websites:
            print(f"\n   Websites ({len(result.websites)}):")
            for website in result.websites:
                print(f"     - {website}")
        
        print("\n" + "-" * 80)


async def export_to_json(db_name: str, output_file: str):
    """Export database to JSON file"""
    db = Database(db_name)
    await db.init()
    
    results = await db.get_aggregated_results()
    
    export_data = []
    for result in results:
        export_data.append({
            "person": {
                "name": result.person.name,
                "company": result.person.company,
                "title": result.person.title,
                "linkedin_url": result.person.linkedin_url
            },
            "emails": [
                {
                    "email": e.email,
                    "source": e.source,
                    "confidence": e.confidence,
                    "verified": e.verified
                } for e in result.emails
            ],
            "social_profiles": [
                {
                    "platform": s.platform,
                    "handle": s.handle,
                    "url": s.url,
                    "confidence": s.confidence,
                    "source": s.source
                } for s in result.social_profiles
            ],
            "websites": result.websites
        })
    
    with open(output_file, 'w') as f:
        json.dump(export_data, f, indent=2)
    
    print(f"\nExported {len(export_data)} records to {output_file}")


async def main():
    """Main function to view enrichment database"""
    print("\nDatabase Viewer")
    print("=" * 80)
    
    # View enrichment database
    try:
        await view_enrichment_db()
    except Exception as e:
        print(f"\nError viewing enrichment.db: {e}")
        import traceback
        traceback.print_exc()
    
    # Export options
    print("\n" + "=" * 80)
    print("Export Options:")
    print("To export to JSON, uncomment this line:")
    print("  await export_to_json('enrichment.db', 'enrichment_export.json')")
    
    # Uncomment to export:
    # await export_to_json('enrichment.db', 'enrichment_export.json')


if __name__ == "__main__":
    asyncio.run(main())

