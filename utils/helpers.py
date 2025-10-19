"""
Utility helpers for email and domain extraction.
"""

import re
from typing import List


class EmailExtractor:
    """Simple email extraction utility."""
    
    @staticmethod
    def extract_emails(text: str) -> List[str]:
        """
        Extract email addresses from text using regex.
        
        Args:
            text: Text to extract emails from
            
        Returns:
            List of unique email addresses found
        """
        if not text:
            return []
        
        # Email regex pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text, re.IGNORECASE)
        
        # Convert to lowercase and deduplicate
        emails = [email.lower() for email in emails]
        return list(set(emails))


class DomainExtractor:
    """Simple domain extraction utility."""
    
    @staticmethod
    def extract_domains(text: str) -> List[str]:
        """
        Extract domain names from text using regex.
        
        Args:
            text: Text to extract domains from
            
        Returns:
            List of unique domain names found
        """
        if not text:
            return []
        
        # Domain regex pattern
        domain_pattern = r'\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}\b'
        domains = re.findall(domain_pattern, text, re.IGNORECASE)
        
        # Convert to lowercase and deduplicate
        domains = [domain.lower() for domain in domains]
        return list(set(domains))
