"""
Deduplicator validator for removing and merging duplicate results.

This validator identifies and removes duplicate emails, Twitter handles,
and other results, merging metadata when appropriate.
"""

from typing import List, Dict, Any, Set
from .base import BaseValidator
from ..models import EnrichmentResult, EmailResult, TwitterResult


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
        
        # Deduplicate Twitter handles
        result.twitter_handles = self._deduplicate_twitter_handles(result.twitter_handles)
        
        # Deduplicate websites
        result.websites = self._deduplicate_websites(result.websites)
        
        # Update overall confidence
        if result.emails or result.twitter_handles:
            all_confidences = []
            if result.emails:
                all_confidences.extend([email.confidence for email in result.emails])
            if result.twitter_handles:
                all_confidences.extend([twitter.confidence for twitter in result.twitter_handles])
            
            if all_confidences:
                result.confidence = sum(all_confidences) / len(all_confidences)
        
        # Add metadata about deduplication
        result.raw_data['deduplication'] = {
            'emails_deduplicated': len(result.emails),
            'twitter_deduplicated': len(result.twitter_handles),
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
    
    def _deduplicate_twitter_handles(self, twitter_handles: List[TwitterResult]) -> List[TwitterResult]:
        """Remove duplicate Twitter handles, keeping the best version of each"""
        if not twitter_handles:
            return []
        
        # Group by handle (case-insensitive)
        handle_groups = {}
        for handle in twitter_handles:
            key = handle.handle.lower()
            if key not in handle_groups:
                handle_groups[key] = []
            handle_groups[key].append(handle)
        
        # Keep the best version of each handle
        deduplicated = []
        for handle_group in handle_groups.values():
            if len(handle_group) == 1:
                deduplicated.append(handle_group[0])
            else:
                # Merge multiple versions
                merged_handle = self._merge_twitter_handles(handle_group)
                deduplicated.append(merged_handle)
        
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
    
    def _merge_twitter_handles(self, handle_group: List[TwitterResult]) -> TwitterResult:
        """Merge multiple Twitter handle results into one"""
        if not handle_group:
            return None
        
        if len(handle_group) == 1:
            return handle_group[0]
        
        # Find the best handle (highest confidence)
        best_handle = max(handle_group, key=lambda x: x.confidence)
        
        # Merge metadata if enabled
        if self.merge_metadata:
            merged_metadata = {}
            sources = set()
            
            for handle in handle_group:
                sources.add(handle.source)
                for key, value in handle.metadata.items():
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
            merged_metadata['duplicate_count'] = len(handle_group)
            
            best_handle.metadata = merged_metadata
        
        return best_handle
    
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
        return bool(result.emails or result.twitter_handles or result.websites)
