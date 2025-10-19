"""
Confidence threshold validator for filtering results below a given confidence score.

This validator removes results that don't meet the minimum confidence threshold,
helping to ensure only high-quality data is kept.
"""

from typing import List, Dict, Any
from .base import BaseValidator
from ..models import EnrichmentResult, EmailResult, SocialProfileResult


class ConfidenceThresholdValidator(BaseValidator):
    """
    Filters results based on confidence threshold.
    
    This validator removes emails, Twitter handles, and other results
    that don't meet the minimum confidence threshold.
    """
    
    name = "confidence_threshold"
    description = "Filters results below minimum confidence threshold"
    
    def __init__(self, min_confidence: float = 50.0):
        """
        Initialize confidence threshold validator.
        
        Args:
            min_confidence: Minimum confidence score (0-100) to keep results
        """
        self.min_confidence = min_confidence
    
    async def _validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """Filter results based on confidence threshold"""
        # Filter emails
        original_email_count = len(result.emails)
        result.emails = [
            email for email in result.emails
            if email.confidence >= self.min_confidence
        ]
        
        # Filter social profiles
        original_social_count = len(result.social_profiles)
        result.social_profiles = [
            social for social in result.social_profiles
            if social.confidence >= self.min_confidence
        ]
        
        # Update overall confidence if we have results
        if result.emails or result.social_profiles:
            all_confidences = []
            if result.emails:
                all_confidences.extend([email.confidence for email in result.emails])
            if result.social_profiles:
                all_confidences.extend([social.confidence for social in result.social_profiles])
            
            if all_confidences:
                result.confidence = sum(all_confidences) / len(all_confidences)
        
        # Add metadata about filtering
        result.raw_data['confidence_filtering'] = {
            'min_confidence': self.min_confidence,
            'emails_filtered': original_email_count - len(result.emails),
            'social_profiles_filtered': original_social_count - len(result.social_profiles),
            'emails_kept': len(result.emails),
            'social_profiles_kept': len(result.social_profiles)
        }
        
        return result
    
    def can_validate(self, result: EnrichmentResult) -> bool:
        """Only validate if there are results to filter"""
        return bool(result.emails or result.social_profiles)
