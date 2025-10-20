"""
Social Profile Validators

Provides regex-based and LLM-based validation for social media profiles.
"""

import re
import os
import asyncio
from typing import Optional, Dict, Any
from dataclasses import dataclass
import httpx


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
    Validates Instagram, GitHub, and X.com (Twitter) URLs.
    """
    
    # Platform patterns
    PLATFORM_PATTERNS = {
        'instagram': [
            r'https?://(?:www\.)?instagram\.com/([a-zA-Z0-9._]+)/?',
            r'https?://(?:www\.)?instagram\.com/p/[a-zA-Z0-9_-]+/?.*'
        ],
        'github': [
            r'https?://(?:www\.)?github\.com/([a-zA-Z0-9._-]+)/?',
            r'https?://(?:www\.)?github\.com/([a-zA-Z0-9._-]+)/[a-zA-Z0-9._-]+/?'
        ],
        'twitter': [
            r'https?://(?:www\.)?twitter\.com/([a-zA-Z0-9_]+)/?',
            r'https?://(?:www\.)?x\.com/([a-zA-Z0-9_]+)/?'
        ]
    }
    
    # Handle validation patterns
    HANDLE_PATTERNS = {
        'instagram': r'^[a-zA-Z0-9._]{1,30}$',
        'github': r'^[a-zA-Z0-9._-]{1,39}$',
        'twitter': r'^[a-zA-Z0-9_]{1,15}$'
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


class LLMValidator:
    """
    Generic LLM-based validator using Google Generative AI.
    Can validate any text/data based on a custom prompt.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize LLM validator.
        
        Args:
            api_key: Google AI API key (defaults to GOOGLE_AI_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("GOOGLE_AI_API_KEY")
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent"
        
        if not self.api_key:
            raise ValueError("Google AI API key is required. Set GOOGLE_AI_API_KEY environment variable.")
    
    async def validate(self, prompt: str) -> ValidationResult:
        """
        Validate using LLM with custom prompt.
        
        Args:
            prompt: Custom prompt for validation
            
        Returns:
            ValidationResult with LLM response and confidence
        """
        try:
            response_text = await self._call_gemini_api(prompt)
            confidence = self._extract_confidence(response_text)
            is_valid = self._extract_validity(response_text)
            
            return ValidationResult(
                is_valid=is_valid,
                confidence=confidence,
                response=response_text,
                metadata={'api_used': 'gemini-pro'}
            )
            
        except Exception as e:
            return ValidationResult(
                is_valid=False,
                confidence=0.0,
                response=f"Error: {str(e)}",
                metadata={'error': str(e), 'api_used': 'gemini-pro'}
            )
    
    async def _call_gemini_api(self, prompt: str) -> str:
        """Make API call to Google Generative AI"""
        headers = {
            "Content-Type": "application/json",
        }
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": prompt
                }]
            }]
        }
        
        params = {
            "key": self.api_key
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.base_url,
                headers=headers,
                json=payload,
                params=params
            )
            
            if response.status_code != 200:
                raise Exception(f"API call failed with status {response.status_code}: {response.text}")
            
            data = response.json()
            
            if "candidates" not in data or not data["candidates"]:
                raise Exception("No response from API")
            
            candidate = data["candidates"][0]
            if "content" not in candidate or "parts" not in candidate["content"]:
                raise Exception("Invalid API response format")
            
            return candidate["content"]["parts"][0]["text"]
    
    def _extract_confidence(self, response: str) -> float:
        """Extract confidence score from LLM response"""
        # Look for confidence patterns
        confidence_patterns = [
            r'confidence[:\s]+(\d+)',
            r'(\d+)%',
            r'(\d+)/100',
            r'score[:\s]+(\d+)'
        ]
        
        for pattern in confidence_patterns:
            match = re.search(pattern, response, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    continue
        
        # Default confidence based on response content
        if any(word in response.lower() for word in ['valid', 'yes', 'true', 'correct']):
            return 75.0
        elif any(word in response.lower() for word in ['invalid', 'no', 'false', 'incorrect']):
            return 25.0
        else:
            return 50.0
    
    def _extract_validity(self, response: str) -> bool:
        """Extract validity from LLM response"""
        response_lower = response.lower()
        
        # Positive indicators
        if any(word in response_lower for word in ['valid', 'yes', 'true', 'correct', 'confirmed']):
            return True
        
        # Negative indicators
        if any(word in response_lower for word in ['invalid', 'no', 'false', 'incorrect', 'rejected']):
            return False
        
        # Default to True if unclear
        return True
