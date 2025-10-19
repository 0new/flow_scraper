"""
SMTP validator for verifying email addresses via SMTP.

This validator attempts to verify email addresses by connecting to the
mail server and checking if the email address exists.
"""

import asyncio
import smtplib
import socket
from typing import List, Dict, Any
from .base import BaseValidator
from ..models import EnrichmentResult, EmailResult


class SMTPValidator(BaseValidator):
    """
    Validates email addresses using SMTP verification.
    
    This validator connects to the mail server and attempts to verify
    if the email address exists without actually sending an email.
    """
    
    name = "smtp_validator"
    description = "Validates email addresses via SMTP verification"
    
    def __init__(self, timeout: int = 10, max_concurrent: int = 5):
        """
        Initialize SMTP validator.
        
        Args:
            timeout: Timeout for SMTP connections in seconds
            max_concurrent: Maximum concurrent SMTP checks
        """
        self.timeout = timeout
        self.max_concurrent = max_concurrent
    
    async def _validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """Validate email addresses using SMTP"""
        if not result.emails:
            return result
        
        # Process emails in batches to avoid overwhelming servers
        validated_emails = []
        for i in range(0, len(result.emails), self.max_concurrent):
            batch = result.emails[i:i + self.max_concurrent]
            batch_tasks = [self._validate_single_email(email) for email in batch]
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            for email, validated_email in zip(batch, batch_results):
                if isinstance(validated_email, Exception):
                    # Keep original email if validation fails
                    validated_emails.append(email)
                else:
                    validated_emails.append(validated_email)
        
        # Update result with validated emails
        result.emails = validated_emails
        
        # Update overall confidence based on validation results
        if result.emails:
            verified_count = sum(1 for email in result.emails if email.verified)
            result.confidence = (verified_count / len(result.emails)) * 100
        
        return result
    
    async def _validate_single_email(self, email: EmailResult) -> EmailResult:
        """Validate a single email address"""
        try:
            # Extract domain from email
            domain = email.email.split('@')[1]
            
            # Get MX record
            mx_records = await self._get_mx_records(domain)
            if not mx_records:
                return email  # Keep original if no MX records
            
            # Try to verify with the first MX record
            mx_host = mx_records[0]
            is_valid = await self._check_email_exists(email.email, mx_host)
            
            # Update email result
            email.verified = is_valid
            email.metadata['smtp_checked'] = True
            email.metadata['mx_host'] = mx_host
            
            if is_valid:
                email.confidence = min(email.confidence + 20, 100)  # Boost confidence
            else:
                email.confidence = max(email.confidence - 10, 0)  # Reduce confidence
            
            return email
            
        except Exception as e:
            # Keep original email if validation fails
            email.metadata['smtp_error'] = str(e)
            return email
    
    async def _get_mx_records(self, domain: str) -> List[str]:
        """Get MX records for domain"""
        try:
            import dns.resolver
            mx_records = dns.resolver.resolve(domain, 'MX')
            return [str(mx.exchange).rstrip('.') for mx in mx_records]
        except Exception:
            # Fallback to socket-based approach
            try:
                import socket
                mx_records = socket.getaddrinfo(domain, 25)
                return [record[4][0] for record in mx_records]
            except Exception:
                return []
    
    async def _check_email_exists(self, email: str, mx_host: str) -> bool:
        """Check if email exists on the mail server"""
        try:
            # Create SMTP connection
            server = smtplib.SMTP(timeout=self.timeout)
            server.set_debuglevel(0)
            
            # Connect to mail server
            server.connect(mx_host, 25)
            server.helo('localhost')
            
            # Check if email exists
            server.mail('test@example.com')
            code, message = server.rcpt(email)
            server.quit()
            
            # 250 means accepted, anything else means rejected
            return code == 250
            
        except Exception:
            return False
    
    def can_validate(self, result: EnrichmentResult) -> bool:
        """Only validate if there are emails to check"""
        return bool(result.emails)
