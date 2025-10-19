"""
Email pattern generator for creating email candidates from person information.

This generator creates various email pattern candidates based on common
email formats used by companies.
"""

import re
from typing import Dict, List, Any
from .base import BaseGenerator
from ..models import Person


class EmailPatternsGenerator(BaseGenerator):
    """
    Generates email pattern candidates from person information.
    
    Creates various email formats like:
    - firstname.lastname@company.com
    - firstname@company.com
    - flastname@company.com
    - etc.
    """
    
    name = "email_patterns"
    description = "Generates email pattern candidates from person information"
    
    def __init__(self, patterns: List[str] = None):
        """
        Initialize email patterns generator.
        
        Args:
            patterns: List of email patterns to use. If None, uses default patterns.
        """
        self.patterns = patterns or [
            "{firstname}.{lastname}@{domain}",
            "{firstname}@{domain}",
            "{firstname}{lastname}@{domain}",
            "{f}{lastname}@{domain}",
            "{firstname}.{l}@{domain}",
            "{firstname}_{lastname}@{domain}",
            "{firstname}-{lastname}@{domain}",
            "{f}.{lastname}@{domain}",
            "{lastname}.{firstname}@{domain}",
            "{lastname}{firstname}@{domain}",
            "{l}.{firstname}@{domain}",
            "{l}{firstname}@{domain}",
            "{firstname}{l}@{domain}",
            "{f}{l}@{domain}",
            "{firstname}.{middle_initial}.{lastname}@{domain}",
        ]
    
    async def _generate(self, person: Person) -> Dict[str, Any]:
        """Generate email pattern candidates"""
        if not person.name or not person.company:
            return {"email_patterns": []}
        
        # Extract name components
        name_parts = self._extract_name_parts(person.name)
        if not name_parts:
            return {"email_patterns": []}
        
        # Generate domain candidates
        domains = self._generate_domain_candidates(person.company)
        if not domains:
            return {"email_patterns": []}
        
        # Generate email patterns
        email_candidates = []
        for pattern in self.patterns:
            for domain in domains:
                email = self._apply_pattern(pattern, name_parts, domain)
                if email and self._is_valid_email(email):
                    email_candidates.append({
                        "email": email,
                        "pattern": pattern,
                        "domain": domain,
                        "confidence": self._calculate_confidence(pattern, name_parts)
                    })
        
        return {
            "email_patterns": email_candidates,
            "name_parts": name_parts,
            "domains": domains
        }
    
    def _extract_name_parts(self, full_name: str) -> Dict[str, str]:
        """Extract name components from full name"""
        if not full_name:
            return {}
        
        # Clean and split name
        name = full_name.strip().lower()
        parts = re.split(r'[\s\-\.]+', name)
        parts = [p for p in parts if p]  # Remove empty parts
        
        if not parts:
            return {}
        
        # Extract components
        firstname = parts[0]
        lastname = parts[-1] if len(parts) > 1 else ""
        middle_initial = parts[1][0] if len(parts) > 2 else ""
        
        return {
            "firstname": firstname,
            "lastname": lastname,
            "f": firstname[0] if firstname else "",
            "l": lastname[0] if lastname else "",
            "middle_initial": middle_initial,
            "full_name": full_name
        }
    
    def _generate_domain_candidates(self, company: str) -> List[str]:
        """Generate domain candidates from company name"""
        if not company:
            return []
        
        # Clean company name
        company_clean = re.sub(r'[^\w\s]', '', company.lower())
        company_words = company_clean.split()
        
        if not company_words:
            return []
        
        # Generate domain variations
        domains = []
        
        # Full company name
        full_name = ''.join(company_words)
        domains.extend([
            f"{full_name}.com",
            f"{full_name}.org",
            f"{full_name}.net",
            f"{full_name}.co",
            f"{full_name}.io",
        ])
        
        # First word only
        if len(company_words) > 1:
            first_word = company_words[0]
            domains.extend([
                f"{first_word}.com",
                f"{first_word}.org",
                f"{first_word}.net",
                f"{first_word}.co",
                f"{first_word}.io",
            ])
        
        # Abbreviated versions
        if len(company_words) > 1:
            abbrev = ''.join(word[0] for word in company_words)
            domains.extend([
                f"{abbrev}.com",
                f"{abbrev}.org",
                f"{abbrev}.net",
                f"{abbrev}.co",
                f"{abbrev}.io",
            ])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_domains = []
        for domain in domains:
            if domain not in seen:
                seen.add(domain)
                unique_domains.append(domain)
        
        return unique_domains
    
    def _apply_pattern(self, pattern: str, name_parts: Dict[str, str], domain: str) -> str:
        """Apply pattern to name parts and domain"""
        try:
            # Replace placeholders
            email = pattern
            email = email.replace("{domain}", domain)
            for key, value in name_parts.items():
                email = email.replace(f"{{{key}}}", value)
            
            # Clean up any remaining placeholders
            email = re.sub(r'\{[^}]+\}', '', email)
            email = email.replace('..', '.').replace('@@', '@')
            
            return email.lower().strip()
        except Exception:
            return ""
    
    def _is_valid_email(self, email: str) -> bool:
        """Check if email is valid format"""
        if not email or '@' not in email:
            return False
        
        # Basic email validation
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def _calculate_confidence(self, pattern: str, name_parts: Dict[str, str]) -> float:
        """Calculate confidence score for pattern based on name parts available"""
        # Higher confidence for patterns that use more name parts
        confidence = 50.0  # Base confidence
        
        # Boost confidence based on pattern complexity
        if "{firstname}.{lastname}" in pattern:
            confidence += 20
        elif "{firstname}" in pattern and "{lastname}" in pattern:
            confidence += 15
        elif "{firstname}" in pattern:
            confidence += 10
        
        # Boost confidence if we have good name parts
        if name_parts.get("firstname") and name_parts.get("lastname"):
            confidence += 15
        elif name_parts.get("firstname"):
            confidence += 10
        
        # Cap at 100
        return min(confidence, 100.0)
