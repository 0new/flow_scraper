"""
Deduplicator validator for removing and merging duplicate results.

This validator identifies and removes duplicate emails, Twitter handles,
and other results, merging metadata when appropriate.
"""

from typing import List, Dict, Any, Set
from .base import BaseValidator
from ..models import EnrichmentResult, EmailResult, SocialProfileResult


class DeduplicatorValidator(BaseValidator):
    """
    Removes and merges duplicate results.
    
    This validator identifies duplicates based on email addresses and
    Twitter handles, merging metadata and keeping the highest confidence
    version of each unique result.
    """
    
    name = "deduplicator"
    description = "Removes and merges duplicate results"
    
    def __init__(self, merge_metadata: bool = True):
        """
        Initialize deduplicator validator.
        
        Args:
            merge_metadata: If True, merge metadata from duplicate results
        """
        self.merge_metadata = merge_metadata
    
    async def _validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """Remove and merge duplicate results"""
        # Deduplicate emails
        result.emails = self._deduplicate_emails(result.emails)
        
        # Deduplicate social profiles
        result.social_profiles = self._deduplicate_social_profiles(result.social_profiles)
        
        # Deduplicate websites
        result.websites = self._deduplicate_websites(result.websites)
        
        # Update overall confidence
        if result.emails or result.social_profiles:
            all_confidences = []
            if result.emails:
                all_confidences.extend([email.confidence for email in result.emails])
            if result.social_profiles:
                all_confidences.extend([social.confidence for social in result.social_profiles])
            
            if all_confidences:
                result.confidence = sum(all_confidences) / len(all_confidences)
        
        # Add metadata about deduplication
        result.raw_data['deduplication'] = {
            'emails_deduplicated': len(result.emails),
            'social_profiles_deduplicated': len(result.social_profiles),
            'websites_deduplicated': len(result.websites)
        }
        
        return result
    
    def _deduplicate_emails(self, emails: List[EmailResult]) -> List[EmailResult]:
        """Remove duplicate emails, keeping the best version of each"""
        if not emails:
            return []
        
        # Group by email address (case-insensitive)
        email_groups = {}
        for email in emails:
            key = email.email.lower()
            if key not in email_groups:
                email_groups[key] = []
            email_groups[key].append(email)
        
        # Keep the best version of each email
        deduplicated = []
        for email_group in email_groups.values():
            if len(email_group) == 1:
                deduplicated.append(email_group[0])
            else:
                # Merge multiple versions
                merged_email = self._merge_emails(email_group)
                deduplicated.append(merged_email)
        
        return deduplicated
    
    def _deduplicate_social_profiles(self, social_profiles: List[SocialProfileResult]) -> List[SocialProfileResult]:
        """Remove duplicate social profiles, keeping the best version of each"""
        if not social_profiles:
            return []
        
        # Group by platform and handle (case-insensitive)
        profile_groups = {}
        for profile in social_profiles:
            key = (profile.platform.lower(), profile.handle.lower())
            if key not in profile_groups:
                profile_groups[key] = []
            profile_groups[key].append(profile)
        
        # Keep the best version of each profile
        deduplicated = []
        for profile_group in profile_groups.values():
            if len(profile_group) == 1:
                deduplicated.append(profile_group[0])
            else:
                # Merge multiple versions
                merged_profile = self._merge_social_profiles(profile_group)
                deduplicated.append(merged_profile)
        
        return deduplicated
    
    def _deduplicate_websites(self, websites: List[str]) -> List[str]:
        """Remove duplicate websites"""
        if not websites:
            return []
        
        # Normalize URLs for comparison
        normalized = set()
        deduplicated = []
        
        for website in websites:
            normalized_url = self._normalize_url(website)
            if normalized_url not in normalized:
                normalized.add(normalized_url)
                deduplicated.append(website)
        
        return deduplicated
    
    def _merge_emails(self, email_group: List[EmailResult]) -> EmailResult:
        """Merge multiple email results into one"""
        if not email_group:
            return None
        
        if len(email_group) == 1:
            return email_group[0]
        
        # Find the best email (highest confidence)
        best_email = max(email_group, key=lambda x: x.confidence)
        
        # Merge metadata if enabled
        if self.merge_metadata:
            merged_metadata = {}
            sources = set()
            
            for email in email_group:
                sources.add(email.source)
                for key, value in email.metadata.items():
                    if key not in merged_metadata:
                        merged_metadata[key] = value
                    elif isinstance(value, list) and isinstance(merged_metadata[key], list):
                        # Merge lists
                        merged_metadata[key].extend(value)
                    elif isinstance(value, set) and isinstance(merged_metadata[key], set):
                        # Merge sets
                        merged_metadata[key].update(value)
            
            # Add deduplication info
            merged_metadata['merged_from'] = list(sources)
            merged_metadata['duplicate_count'] = len(email_group)
            
            best_email.metadata = merged_metadata
        
        return best_email
    
    def _merge_social_profiles(self, profile_group: List[SocialProfileResult]) -> SocialProfileResult:
        """Merge multiple social profile results into one"""
        if not profile_group:
            return None
        
        if len(profile_group) == 1:
            return profile_group[0]
        
        # Find the best profile (highest confidence)
        best_profile = max(profile_group, key=lambda x: x.confidence)
        
        # Merge metadata if enabled
        if self.merge_metadata:
            merged_metadata = {}
            sources = set()
            
            for profile in profile_group:
                sources.add(profile.source)
                for key, value in profile.metadata.items():
                    if key not in merged_metadata:
                        merged_metadata[key] = value
                    elif isinstance(value, list) and isinstance(merged_metadata[key], list):
                        # Merge lists
                        merged_metadata[key].extend(value)
                    elif isinstance(value, set) and isinstance(merged_metadata[key], set):
                        # Merge sets
                        merged_metadata[key].update(value)
            
            # Add deduplication info
            merged_metadata['merged_from'] = list(sources)
            merged_metadata['duplicate_count'] = len(profile_group)
            
            best_profile.metadata = merged_metadata
        
        return best_profile
    
    def _normalize_url(self, url: str) -> str:
        """Normalize URL for comparison"""
        if not url:
            return ""
        
        # Convert to lowercase
        url = url.lower()
        
        # Remove protocol
        if url.startswith(('http://', 'https://')):
            url = url.split('://', 1)[1]
        
        # Remove www prefix
        if url.startswith('www.'):
            url = url[4:]
        
        # Remove trailing slash
        if url.endswith('/'):
            url = url[:-1]
        
        return url
    
    def can_validate(self, result: EnrichmentResult) -> bool:
        """Only validate if there are results to deduplicate"""
        return bool(result.emails or result.social_profiles or result.websites)
