"""
Email syntax validator for validating email format.

This validator checks if email addresses have valid syntax according to
RFC standards and common email validation rules.
"""

import re
from typing import List, Dict, Any
from .base import BaseValidator
from ..models import EnrichmentResult, EmailResult


class EmailSyntaxValidator(BaseValidator):
    """
    Validates email addresses for proper syntax.
    
    This validator checks email format against RFC standards and
    common validation rules to ensure emails are properly formatted.
    """
    
    name = "email_syntax"
    description = "Validates email addresses for proper syntax"
    
    def __init__(self, strict_mode: bool = True):
        """
        Initialize email syntax validator.
        
        Args:
            strict_mode: If True, use strict RFC validation; if False, use lenient validation
        """
        self.strict_mode = strict_mode
        
        # Basic email regex (lenient)
        self.basic_pattern = re.compile(
            r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        )
        
        # Strict RFC 5322 compliant regex
        self.strict_pattern = re.compile(
            r'^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
        )
        
        # Common invalid patterns to catch
        self.invalid_patterns = [
            r'\.{2,}',  # Multiple consecutive dots
            r'^\.',     # Starts with dot
            r'\.$',     # Ends with dot
            r'@.*@',    # Multiple @ symbols
            r'^@',      # Starts with @
            r'@$',      # Ends with @
            r'\.@',     # Dot before @
            r'@\.',     # @ before dot
        ]
    
    async def _validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """Validate email syntax"""
        if not result.emails:
            return result
        
        # Validate each email
        validated_emails = []
        for email in result.emails:
            validated_email = await self._validate_single_email(email)
            validated_emails.append(validated_email)
        
        # Update result with validated emails
        result.emails = validated_emails
        
        # Update overall confidence based on validation results
        if result.emails:
            valid_count = sum(1 for email in result.emails if self._is_valid_syntax(email.email))
            result.confidence = (valid_count / len(result.emails)) * 100
        
        return result
    
    async def _validate_single_email(self, email: EmailResult) -> EmailResult:
        """Validate a single email address"""
        is_valid = self._is_valid_syntax(email.email)
        
        # Update email result
        email.metadata['syntax_validated'] = True
        email.metadata['syntax_valid'] = is_valid
        
        if is_valid:
            # Boost confidence for valid syntax
            email.confidence = min(email.confidence + 10, 100)
        else:
            # Reduce confidence for invalid syntax
            email.confidence = max(email.confidence - 30, 0)
        
        return email
    
    def _is_valid_syntax(self, email: str) -> bool:
        """Check if email has valid syntax"""
        if not email or not isinstance(email, str):
            return False
        
        # Check for invalid patterns
        for pattern in self.invalid_patterns:
            if re.search(pattern, email):
                return False
        
        # Check against regex pattern
        if self.strict_mode:
            return bool(self.strict_pattern.match(email))
        else:
            return bool(self.basic_pattern.match(email))
    
    def can_validate(self, result: EnrichmentResult) -> bool:
        """Only validate if there are emails to check"""
        return bool(result.emails)
