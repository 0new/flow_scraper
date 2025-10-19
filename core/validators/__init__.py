"""
Validators package for the new four-component architecture.
"""

from .base import BaseValidator
from .email_syntax import EmailSyntaxValidator
from .confidence_threshold import ConfidenceThresholdValidator
from .deduplicator import DeduplicatorValidator

# For backward compatibility, create aliases
EmailValidator = EmailSyntaxValidator
ConfidenceScorer = ConfidenceThresholdValidator

# Note: NameMatcher and CompanyMatcher are not implemented yet
# They can be added when needed

__all__ = [
    'BaseValidator',
    'EmailSyntaxValidator', 
    'ConfidenceThresholdValidator',
    'DeduplicatorValidator',
    'EmailValidator',  # Alias for EmailSyntaxValidator
    'ConfidenceScorer',  # Alias for ConfidenceThresholdValidator
]
