"""
Search utilities for URL scoring and analysis.
"""

from typing import List, Tuple
import re


class SearchUtils:
    """Utility class for search-related operations."""
    
    @staticmethod
    def score_urls(urls: List[str], person=None) -> List[Tuple[str, float]]:
        """
        Score URLs based on relevance to the person.
        
        Args:
            urls: List of URLs to score
            person: Person object for context (optional)
            
        Returns:
            List of (url, score) tuples sorted by score (highest first)
        """
        if not urls:
            return []
        
        scored_urls = []
        
        for url in urls:
            score = 0.0
            
            # Basic scoring based on URL patterns
            if person:
                # Check for name in URL
                if person.name:
                    name_parts = person.name.lower().split()
                    for part in name_parts:
                        if part in url.lower():
                            score += 20
                
                # Check for company in URL
                if person.company:
                    company_parts = person.company.lower().split()
                    for part in company_parts:
                        if part in url.lower():
                            score += 30
            
            # Domain-based scoring
            if 'linkedin.com' in url.lower():
                score += 40
            elif 'github.com' in url.lower():
                score += 35
            elif 'twitter.com' in url.lower() or 'x.com' in url.lower():
                score += 30
            elif 'about' in url.lower() or 'team' in url.lower():
                score += 25
            elif 'contact' in url.lower():
                score += 20
            
            # Penalize certain domains
            if any(domain in url.lower() for domain in ['wikipedia.org', 'youtube.com', 'facebook.com']):
                score -= 20
            
            # Ensure score is between 0 and 100
            score = max(0, min(100, score))
            
            scored_urls.append((url, score))
        
        # Sort by score (highest first)
        scored_urls.sort(key=lambda x: x[1], reverse=True)
        
        return scored_urls
    
    @staticmethod
    def get_domain_from_url(url: str) -> str:
        """
        Extract domain from URL.
        
        Args:
            url: URL to extract domain from
            
        Returns:
            Domain name
        """
        if not url:
            return ""
        
        # Simple domain extraction
        if '://' in url:
            url = url.split('://', 1)[1]
        
        if '/' in url:
            url = url.split('/', 1)[0]
        
        return url.lower()
