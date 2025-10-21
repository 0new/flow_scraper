"""
Social Profile Validators

Provides regex-based and LLM-based validation for social media profiles.
"""

import re
import os
import asyncio
import json
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
import httpx

from .base import BaseValidator
from ..models import EnrichmentResult, SocialProfileResult, Person

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result from a validation operation"""
    is_valid: bool
    confidence: float  # 0-100
    platform: Optional[str] = None
    handle: Optional[str] = None
    url: Optional[str] = None
    response: Optional[str] = None  # For LLM responses
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class RegexSocialValidator:
    """
    Regex-based validator for social media profiles.
    Validates Instagram, GitHub, and X.com (formerly Twitter) URLs.
    """
    
    # Platform patterns
    PLATFORM_PATTERNS = {
        'instagram': [
            # Profile URLs only - exclude posts, reels, stories, etc.
            r'https?://(?:www\.)?instagram\.com/([a-zA-Z0-9._-]+)/?$',
            r'https?://(?:www\.)?instagram\.com/([a-zA-Z0-9._-]+)$'
        ],
        'github': [
            r'https?://(?:www\.)?github\.com/([a-zA-Z0-9._-]+)/?',
            r'https?://(?:www\.)?github\.com/([a-zA-Z0-9._-]+)/[a-zA-Z0-9._-]+/?'
        ],
        'x': [
            r'https?://(?:www\.)?x\.com/([a-zA-Z0-9_]+)/?',
            r'https?://(?:www\.)?twitter\.com/([a-zA-Z0-9_]+)/?'  # Legacy support
        ]
    }
    
    # Handle validation patterns
    HANDLE_PATTERNS = {
        'instagram': r'^[a-zA-Z0-9._-]{1,30}$',
        'github': r'^[a-zA-Z0-9._-]{1,39}$',
        'x': r'^[a-zA-Z0-9_]{1,15}$'
    }
    
    def validate(self, url: str) -> ValidationResult:
        """
        Validate a social media URL using regex patterns.
        
        Args:
            url: URL to validate
            
        Returns:
            ValidationResult with platform, handle, and confidence
        """
        if not url or not isinstance(url, str):
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                url=url,
                metadata={'error': 'Invalid URL input'}
            )
        
        url = url.strip()
        
        # Check for content URLs that should be rejected
        if self._is_content_url(url):
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                platform=None,
                handle=None,
                url=url,
                metadata={'error': 'Content URL detected (not a profile)'}
            )
        
        # Try to match each platform
        for platform, patterns in self.PLATFORM_PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, url, re.IGNORECASE)
                if match:
                    handle = match.group(1) if match.groups() else None
                    
                    # Validate handle format
                    if handle and self._validate_handle(handle, platform):
                        confidence = self._calculate_confidence(url, platform, handle)
                        return ValidationResult(
                            is_valid=True,
                            confidence=confidence,
                            platform=platform,
                            handle=handle,
                            url=url,
                            metadata={'pattern_matched': pattern}
                        )
        
        return ValidationResult(
            is_valid=False,
            confidence=0.0,
            platform=None,
            handle=None,
            url=url,
            metadata={'error': 'No matching platform pattern found'}
        )
    
    def _is_content_url(self, url: str) -> bool:
        """Check if URL is a content URL (post, reel, story) rather than a profile"""
        content_patterns = [
            # Instagram content URLs
            r'instagram\.com/p/',
            r'instagram\.com/reel/',
            r'instagram\.com/stories/',
            r'instagram\.com/tv/',
            r'instagram\.com/explore/',
            r'instagram\.com/explore/tags/',
            r'instagram\.com/accounts/',
            r'instagram\.com/help/',
            r'instagram\.com/about/',
            r'instagram\.com/blog/',
            r'instagram\.com/business/',
            r'instagram\.com/developers/',
            r'instagram\.com/privacy/',
            r'instagram\.com/terms/',
            r'instagram\.com/security/',
            r'instagram\.com/contact/',
            r'instagram\.com/support/',
            
            # X.com (Twitter) content URLs
            r'twitter\.com/i/',
            r'twitter\.com/intent/',
            r'twitter\.com/oauth/',
            r'twitter\.com/account/',
            r'twitter\.com/settings/',
            r'twitter\.com/help/',
            r'twitter\.com/privacy/',
            r'twitter\.com/tos/',
            r'twitter\.com/about/',
            r'twitter\.com/business/',
            r'twitter\.com/developers/',
            r'x\.com/i/',
            r'x\.com/intent/',
            r'x\.com/oauth/',
            r'x\.com/account/',
            r'x\.com/settings/',
            r'x\.com/help/',
            r'x\.com/privacy/',
            r'x\.com/tos/',
            r'x\.com/about/',
            r'x\.com/business/',
            r'x\.com/developers/',
            
            # GitHub content URLs
            r'github\.com/explore',
            r'github\.com/topics',
            r'github\.com/trending',
            r'github\.com/collections',
            r'github\.com/events',
            r'github\.com/sponsors',
            r'github\.com/settings',
            r'github\.com/account',
            r'github\.com/help',
            r'github\.com/about',
            r'github\.com/contact',
            r'github\.com/security',
            r'github\.com/terms',
            r'github\.com/privacy',
        ]
        
        for pattern in content_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return True
        
        return False

    def _validate_handle(self, handle: str, platform: str) -> bool:
        """Validate handle format for specific platform"""
        if not handle:
            return False
        
        pattern = self.HANDLE_PATTERNS.get(platform)
        if not pattern:
            return False
        
        return bool(re.match(pattern, handle))
    
    def _calculate_confidence(self, url: str, platform: str, handle: str) -> float:
        """Calculate confidence score based on various factors"""
        confidence = 60.0  # Base confidence for pattern match
        
        # URL structure bonus
        if url.startswith('https://'):
            confidence += 10
        
        # Handle quality bonus
        if len(handle) >= 3:
            confidence += 10
        
        # Platform-specific bonuses
        if platform == 'github':
            # GitHub handles are more reliable
            confidence += 10
        elif platform == 'instagram':
            # Instagram handles are generally reliable
            confidence += 5
        
        # No special characters in handle (except allowed ones)
        if re.match(r'^[a-zA-Z0-9._-]+$', handle):
            confidence += 10
        
        return min(100.0, confidence)


class ContextualLLMValidator(BaseValidator):
    """
    A Flow-compatible validator that uses an LLM to analyze search result snippets
    for social media profile validation.
    """
    
    name = "contextual_llm_validator"
    description = "Validates social profiles using Google Search snippets and an LLM"

    # Default prompt can be overridden during initialization
    DEFAULT_PROMPT_TEMPLATE = """
        You are an expert data enrichment specialist. Your task is to analyze multiple search results and determine which social media profiles belong to a specific person.

        **Person Details:**
        - Name: "{name}"
        - Current Company: "{company}"
        - Title: "{title}"
        - Location: "{location}"

        **Search Results to Analyze:**
        {search_results}

        **Instructions:**
        1. Analyze ALL the search results provided above. Pay close attention to how the name, company, and other contextual clues in each snippet and URL relate to the person's details.
        2. For each social media profile, determine if it is a **strong, unambiguous match** for the person.
        3. Respond ONLY with a single JSON object inside a markdown code block (```json ... ```). Do not add any other text, explanation, or preamble before or after the JSON block.
        4. The JSON object must have the following structure:
        {{
          "matches": [
            {{
              "url": "the profile URL",
              "is_match": boolean,
              "reasoning": "A brief explanation for your decision. Mention the key evidence you used.",
              "confidence": number,
              "platform": "The social media platform (e.g., 'x', 'github', 'instagram'). Extract from the URL.",
              "handle": "The social media handle/username. Extract from the URL."
            }}
          ]
        }}

        **Guidelines:**
        - Only include profiles that are strong, unambiguous matches (confidence >= 70)
        - Consider name variations, company mentions, location clues, and professional context
        - Be conservative - it's better to miss a match than to include a wrong one
        - Extract platform and handle from the URL structure

        **Example of good matches:**
        - Person: Name: "Jane Doe", Company: "TechCorp"
        - URL: "https://x.com/janedoe_tech", Snippet: "Jane Doe (@janedoe_tech) | X. Software Engineer at @TechCorp..."
        - This would be included with high confidence

        **Example of bad matches:**
        - Person: Name: "John Smith", Company: "Innovate Inc"  
        - URL: "https://github.com/johnsmith", Snippet: "John Smith - Developer from Australia. Working on open-source projects."
        - This would be excluded due to common name and no company context

        Now, analyze all the provided search results and generate the JSON response.
    """

    def __init__(self, api_key: Optional[str] = None, prompt_template: Optional[str] = None):
        """
        Initialize the validator.
        
        Args:
            api_key: Google AI API key (defaults to GOOGLE_AI_API_KEY env var)
            prompt_template: A custom f-string compatible prompt template. Must include
                             placeholders like {name}, {company}, {url}, {snippet}, etc.
        """
        self.api_key = api_key or os.getenv("GOOGLE_AI_API_KEY")
        self.prompt_template = prompt_template or self.DEFAULT_PROMPT_TEMPLATE
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent"
        self.regex_validator = RegexSocialValidator()
        
        if not self.api_key:
            raise ValueError("Google AI API key is required. Set GOOGLE_AI_API_KEY environment variable.")
    
    def can_validate(self, result: EnrichmentResult) -> bool:
        """Only run if search results with snippets are available."""
        return 'search_results_with_snippets' in result.raw_data

    async def _validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """
        Validates social profiles found in search results against the person's data using batched LLM inference.
        This is the main entry point when used in a Flow.
        """
        logger.debug(f"{self.name} starting validation")
        person = result.raw_data.get('person')
        if not person:
            logger.warning(f"{self.name} cannot run without a 'person' object in raw_data")
            return result
            
        search_snippets = result.raw_data.get('search_results_with_snippets', [])
        logger.debug(f"{self.name} found {len(search_snippets)} search results with snippets")
        
        # Filter for relevant social platforms
        social_profiles = []
        for item in search_snippets:
            url = item.get('url', '')
            if any(platform in url for platform in ['x.com', 'twitter.com', 'github', 'instagram', 'linkedin']):
                social_profiles.append(item)
        
        logger.debug(f"{self.name} filtered to {len(social_profiles)} social media profiles")
        logger.debug(f"Social profiles data: {social_profiles}")
        
        if not social_profiles:
            logger.info(f"{self.name} found no social media profiles to validate")
            return result
        
        # Use batched inference for all profiles at once
        validated_profiles = await self._validate_batch(person, social_profiles)
        
        for profile in validated_profiles:
            if profile:
                result.social_profiles.append(profile)

        logger.debug(f"{self.name} validation complete, found {len(validated_profiles)} valid profiles")
        return result

    async def _validate_batch(self, person: Person, social_profiles: List[Dict[str, str]]) -> List[Optional[SocialProfileResult]]:
        """Uses the LLM to validate multiple profiles in a single batch for better efficiency and context."""
        logger.debug(f"Building batch prompt for {len(social_profiles)} profiles")
        prompt = self._build_batch_prompt(person, social_profiles)
        logger.debug(f"Prompt length: {len(prompt)} characters")
        
        try:
            response_text = await self._call_gemini_api(prompt)
            logger.debug(f"LLM response: {response_text[:500]}...")
            parsed_json = self._extract_json_from_response(response_text)
            
            if not parsed_json:
                logger.warning("Failed to parse JSON from LLM response")
                return []
                
            if 'matches' not in parsed_json:
                logger.warning(f"LLM response did not contain expected 'matches' structure. Got: {list(parsed_json.keys())}")
                return []
            
            validated_profiles = []
            for match in parsed_json.get('matches', []):
                # Handle both 'is_match' and 'match' keys for flexibility
                is_match = match.get('is_match') or match.get('match', False)
                if is_match and match.get('confidence', 0) >= 70:
                    url = match.get('url', '')
                    if not url:
                        logger.warning(f"Match found but no URL provided: {match}")
                        continue
                        
                    regex_result = self.regex_validator.validate(url)
                    if regex_result.is_valid:
                        validated_profiles.append(SocialProfileResult(
                            platform=regex_result.platform,
                            handle=regex_result.handle,
                            url=url,
                            source=self.name,
                            confidence=float(match.get('confidence', 85.0)),
                            metadata={
                                'llm_reasoning': match.get('reasoning'),
                                'snippet': self._get_snippet_for_url(social_profiles, url),
                                'validation_method': 'llm_batch'
                            }
                        ))
                    else:
                        logger.warning(f"Regex validation failed for URL: {url}")
            
            logger.info(f"Batched LLM validation found {len(validated_profiles)} valid profiles out of {len(social_profiles)} candidates")
            return validated_profiles
            
        except Exception as e:
            logger.error(f"Error during batched LLM validation: {e}")
            return []
    
    def _get_snippet_for_url(self, social_profiles: List[Dict[str, str]], target_url: str) -> str:
        """Helper to find the snippet for a specific URL."""
        logger.debug(f"Looking for snippet for URL: {target_url}")
        for profile in social_profiles:
            profile_url = profile.get('url', '')
            if profile_url == target_url:
                snippet = profile.get('snippet', '')
                logger.debug(f"Found snippet for {target_url}: {snippet[:100]}...")
                return snippet
        logger.warning(f"No snippet found for URL: {target_url}")
        return ''

    async def _call_gemini_api(self, prompt: str) -> str:
        """Makes the actual API call to the Google Generative AI service."""
        headers = {"Content-Type": "application/json"}
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        params = {"key": self.api_key}
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(self.base_url, headers=headers, json=payload, params=params)
            
            if response.status_code != 200:
                raise Exception(f"API call failed with status {response.status_code}: {response.text}")
            
            data = response.json()
            
            if not data.get("candidates"):
                raise Exception("No response candidates from API")
            
            return data["candidates"][0]["content"]["parts"][0]["text"]

    def _extract_json_from_response(self, text: str) -> Optional[Dict[str, Any]]:
        """Extracts a JSON object from a markdown code block in the LLM's response."""
        match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON from LLM response: {e}")
                return None
        logger.warning("No JSON object found in LLM response.")
        return None

    def _build_batch_prompt(self, person: Person, social_profiles: List[Dict[str, str]]) -> str:
        """Constructs the final prompt using the configured template for batched validation."""
        logger.debug(f"Building prompt for person: {person.name}")
        logger.debug(f"Social profiles structure: {[list(p.keys()) for p in social_profiles]}")
        
        # Format search results for the prompt
        search_results_text = ""
        for i, profile in enumerate(social_profiles, 1):
            url = profile.get('url', '')
            snippet = profile.get('snippet', '')
            logger.debug(f"Profile {i}: url='{url}', snippet='{snippet[:50]}...'")
            search_results_text += f"\n{i}. URL: {url}\n   Snippet: {snippet}\n"
        
        logger.debug(f"Search results text length: {len(search_results_text)}")
        
        try:
            result = self.prompt_template.format(
                name=person.name or "N/A",
                company=person.company or "N/A",
                title=person.title or "N/A",
                location=person.location or "N/A",
                search_results=search_results_text
            )
            logger.debug(f"Prompt built successfully, length: {len(result)}")
            return result
        except KeyError as e:
            logger.error(f"KeyError in prompt template: {e}")
            raise
