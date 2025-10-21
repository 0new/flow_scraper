"""
Test script for social profile validators.

Demonstrates both RegexSocialValidator and generic LLMValidator
using GoogleSearcher to find social media URLs.
"""

import asyncio
import os
from dotenv import load_dotenv
from core.flow.searchers import GoogleSearcher
from core.validators.social_profile_validator import RegexSocialValidator, LLMValidator

# Load environment variables
load_dotenv()


async def main():
    """Main test function"""
    print("🔍 Testing Social Profile Validators")
    print("=" * 50)
    
    # Initialize Google Searcher
    print("1. Searching with GoogleSearcher...")
    searcher = GoogleSearcher()
    
    try:
        result = await searcher.search(
            query="Ayush singh Second brain labs x OR twitter OR instagram OR github"
        )
        urls = result.raw_data.get('search_results', [])
        print(f"   Found {len(urls)} URLs from Google search")
        
        # If no results, use fallback URLs for demonstration
        if not urls:
            print("   No results from Google search, using fallback URLs for demo...")
            urls = [
                'https://www.instagram.com/ai.ayush_singh/?hl=en',
                'https://github.com/shlizee/NeuroAI',
                'https://x.com/ayushsingh_old',
                'https://x.com/ayushsingh'
            ]
        
    except Exception as e:
        print(f"   Error in Google search: {e}")
        print("   Using fallback URLs for demonstration...")
        urls = [
            'https://www.instagram.com/ai.ayush_singh/?hl=en',
            'https://github.com/shlizee/NeuroAI',
            'https://x.com/ayushsingh_old',
            'https://x.com/ayushsingh'
        ]
    
    # Filter social media URLs
    social_platforms = ['x.com', 'twitter.com', 'instagram.com', 'github.com']
    social_urls = [
        url for url in urls 
        if any(platform in url.lower() for platform in social_platforms)
    ]
    
    print(f"   Filtered to {len(social_urls)} social media URLs")
    print()
    
    if not social_urls:
        print("❌ No social media URLs found to test")
        return
    
    # Test Regex Validator
    print("2. Testing RegexSocialValidator...")
    print("-" * 30)
    regex_validator = RegexSocialValidator()
    
    for i, url in enumerate(social_urls, 1):
        print(f"URL {i}: {url}")
        result = regex_validator.validate(url)
        
        if result.is_valid:
            print(f"   ✅ Platform: {result.platform}")
            print(f"   ✅ Handle: {result.handle}")
            print(f"   ✅ Confidence: {result.confidence:.1f}%")
        else:
            print(f"   ❌ Invalid: {result.metadata.get('error', 'Unknown error')}")
        print()
    
    # Test LLM Validator
    print("3. Testing LLMValidator...")
    print("-" * 30)
    
    # Check for API key
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    if not api_key:
        print("❌ GOOGLE_AI_API_KEY not found. Skipping LLM validation.")
        print("   Set the environment variable to test LLM validator.")
        return
    
    try:
        llm_validator = LLMValidator(api_key=api_key)
        
        for i, url in enumerate(social_urls, 1):
            print(f"URL {i}: {url}")
            
            # Create custom prompt for this URL
            prompt = f"""Is this URL a valid social media profile for "Ayush Singh" from "Second Brain Labs"?

URL: {url}

Please analyze if this URL appears to be a legitimate social media profile for the person "Ayush Singh" who works at "Second Brain Labs". Consider:
- Does the URL structure look correct for the platform?
- Does the handle/username seem reasonable?
- Is this likely to be the correct person based on the context?

Respond with:
- VALID or INVALID
- Your confidence level (0-100)
- Brief reasoning

Format: VALID/INVALID | Confidence: X% | Reasoning: [your analysis]"""
            
            try:
                result = await llm_validator.validate(prompt)
                
                print(f"   Response: {result.response}")
                print(f"   Valid: {result.is_valid}")
                print(f"   Confidence: {result.confidence:.1f}%")
                
            except Exception as e:
                print(f"   ❌ Error: {e}")
            
            print()
            
    except Exception as e:
        print(f"❌ Error initializing LLM validator: {e}")
    
    print("✅ Test completed!")


if __name__ == "__main__":
    asyncio.run(main())
