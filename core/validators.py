import re
import smtplib
import socket
from typing import Tuple, Optional
from fuzzywuzzy import fuzz
import dns.resolver
import dns.exception


# Disposable email domains (common ones)
DISPOSABLE_DOMAINS = {
    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
    'tempmail.com', 'guerrillamail.com', '10minutemail.com',
    'mailinator.com', 'throwaway.email', 'yopmail.com',
    'maildrop.cc', 'temp-mail.org'
}

# Role-based email patterns (lower confidence)
ROLE_EMAILS = {
    'info', 'admin', 'support', 'sales', 'hr', 'noreply',
    'contact', 'hello', 'team', 'help', 'service'
}


class EmailValidator:
    """Validate and score email addresses"""
    
    @staticmethod
    def validate_format(email: str) -> bool:
        """Check if email format is valid"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def is_disposable(email: str) -> bool:
        """Check if email is from disposable domain"""
        domain = email.split('@')[1].lower()
        return domain in DISPOSABLE_DOMAINS
    
    @staticmethod
    def is_role_based(email: str) -> bool:
        """Check if email is role-based (info@, admin@, etc.)"""
        local = email.split('@')[0].lower()
        return local in ROLE_EMAILS
    
    @staticmethod
    async def verify_smtp(email: str, domain: str = None) -> Tuple[bool, str]:
        """
        Verify email exists via SMTP (no email sent).
        
        Returns:
            (success: bool, message: str)
        """
        try:
            if not domain:
                domain = email.split('@')[1]
            
            # Get MX records
            mx_records = dns.resolver.resolve(domain, 'MX')
            mx_host = str(mx_records[0].exchange)
            
            # Connect to MX server
            with smtplib.SMTP(timeout=5) as server:
                server.connect(mx_host)
                server.helo(server.local_hostname)
                server.mail('test@test.com')
                
                # Try RCPT TO to verify existence
                code, message = server.rcpt(email)
                
                # 250 = success, email exists
                # 550/551 = email doesn't exist
                if code == 250:
                    return True, "Email verified"
                else:
                    return False, f"SMTP code {code}"
                    
        except dns.exception.DNSException:
            return False, "No MX records"
        except smtplib.SMTPException as e:
            return False, str(e)
        except socket.timeout:
            return False, "Connection timeout"
        except Exception as e:
            return False, str(e)
    
    @staticmethod
    async def detect_catch_all(domain: str) -> bool:
        """
        Detect if domain accepts all emails (catch-all).
        
        Returns:
            True if catch-all, False if not or error
        """
        try:
            # Test with random email
            random_email = f"test_random_12345@{domain}"
            success, _ = await EmailValidator.verify_smtp(random_email, domain)
            return success  # If random email succeeds, it's catch-all
        except:
            return False
    
    @staticmethod
    def score_email(
        email: str,
        smtp_verified: bool = False,
        is_catch_all: bool = False,
        from_source: str = "unknown"
    ) -> float:
        """
        Score email confidence 0-100.
        
        Factors:
        - Format valid: +10
        - Not disposable: +10
        - Not role-based: +20
        - SMTP verified: +40
        - Not catch-all: +10
        - Found multiple ways: +10 (added by orchestrator)
        """
        score = 0.0
        
        # Format check
        if EmailValidator.validate_format(email):
            score += 10
        else:
            return 0.0  # Invalid format = 0
        
        # Not disposable
        if not EmailValidator.is_disposable(email):
            score += 10
        else:
            score -= 5
        
        # Not role-based
        if not EmailValidator.is_role_based(email):
            score += 20
        else:
            score -= 10
        
        # SMTP verified
        if smtp_verified:
            score += 40
        elif not is_catch_all:
            score += 20  # Higher score if not catch-all
        else:
            score -= 10  # Lower score if catch-all
        
        # Direct source bonus
        if from_source in ['linkedin', 'github_commit', 'company_website']:
            score += 10
        
        return min(100, max(0, score))


class NameMatcher:
    """Fuzzy name matching for cross-platform identification"""
    
    COMMON_NICKNAMES = {
        'bob': 'robert',
        'mike': 'michael',
        'bill': 'william',
        'liz': 'elizabeth',
        'rick': 'richard',
        'jim': 'james',
        'tom': 'thomas',
        'alex': 'alexander',
        'dave': 'david',
        'rob': 'robert',
    }
    
    @staticmethod
    def normalize_name(name: str) -> str:
        """Normalize name for matching"""
        if not name:
            return ""
        
        name = name.lower().strip()
        # Replace common nicknames
        first_name = name.split()[0]
        if first_name in NameMatcher.COMMON_NICKNAMES:
            normalized = NameMatcher.COMMON_NICKNAMES[first_name]
            rest = ' '.join(name.split()[1:])
            name = f"{normalized} {rest}".strip()
        
        return name
    
    @staticmethod
    def match_names(name1: str, name2: str, threshold: int = 85) -> bool:
        """
        Check if two names match using fuzzy matching.
        
        Args:
            name1: First name
            name2: Second name
            threshold: Matching threshold (0-100)
            
        Returns:
            True if names match above threshold
        """
        norm1 = NameMatcher.normalize_name(name1)
        norm2 = NameMatcher.normalize_name(name2)
        
        if not norm1 or not norm2:
            return False
        
        ratio = fuzz.token_set_ratio(norm1, norm2)
        return ratio >= threshold
    
    @staticmethod
    def extract_initials(name: str) -> str:
        """Extract initials from name"""
        parts = name.split()
        return ''.join([p[0].lower() for p in parts if p])


class CompanyMatcher:
    """Match company names across platforms"""
    
    COMPANY_SUFFIXES = {
        'inc', 'corp', 'ltd', 'llc', 'pll', 'lp', 'co',
        'ag', 'gmbh', 'sas', 'sarl', 'se', 'nv', 'bv'
    }
    
    @staticmethod
    def normalize_company(name: str) -> str:
        """Normalize company name for matching"""
        if not name:
            return ""
        
        name = name.lower().strip()
        # Remove common suffixes
        parts = name.split()
        if parts[-1] in CompanyMatcher.COMPANY_SUFFIXES:
            parts = parts[:-1]
        
        return ' '.join(parts)
    
    @staticmethod
    def match_companies(company1: str, company2: str, threshold: int = 80) -> bool:
        """
        Check if two company names match.
        
        Returns:
            True if companies match above threshold
        """
        norm1 = CompanyMatcher.normalize_company(company1)
        norm2 = CompanyMatcher.normalize_company(company2)
        
        if not norm1 or not norm2:
            return False
        
        ratio = fuzz.token_set_ratio(norm1, norm2)
        return ratio >= threshold


class ConfidenceScorer:
    """Calculate confidence scores for enrichment results"""
    
    @staticmethod
    def score_result(
        emails_found: int = 0,
        twitter_found: bool = False,
        sources_count: int = 1,
        smtp_verified: bool = False,
    ) -> float:
        """
        Calculate confidence score for overall enrichment.
        
        Returns:
            Score 0-100
        """
        score = 0.0
        
        # Email findings
        if emails_found >= 1:
            score += 30
        if emails_found >= 2:
            score += 15
        if smtp_verified:
            score += 20
        
        # Twitter findings
        if twitter_found:
            score += 20
        
        # Multiple sources
        if sources_count >= 2:
            score += 10
        if sources_count >= 3:
            score += 5
        
        return min(100, score)
    
    @staticmethod
    def adjust_confidence(
        base_confidence: float,
        is_catch_all: bool = False,
        is_disposable: bool = False,
        from_premium_source: bool = False,
    ) -> float:
        """
        Adjust confidence based on flags.
        """
        if is_catch_all:
            base_confidence -= 30
        if is_disposable:
            base_confidence -= 20
        if from_premium_source:
            base_confidence += 15
        
        return min(100, max(0, base_confidence))
