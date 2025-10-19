"""
Social media handle generator for creating social handle candidates from person information.

This generator creates various social media handle candidates based on common
handle formats used across platforms.
"""

import re
from typing import Dict, List, Any
from .base import BaseGenerator
from ..models import Person


class SocialHandlesGenerator(BaseGenerator):
    """
    Generates social media handle candidates from person information.
    
    Creates various handle formats like:
    - @johndoe
    - @john.doe
    - @jdoe
    - @john_doe
    - etc.
    """
    
    name = "social_handles"
    description = "Generates social media handle candidates from person information"
    
    def __init__(self, platforms: List[str] = None):
        """
        Initialize social handles generator.
        
        Args:
            platforms: List of platforms to generate handles for. If None, uses default platforms.
        """
        self.platforms = platforms or [
            "twitter", "linkedin", "instagram", "github", "facebook", "tiktok", "youtube"
        ]
        
        # Platform-specific handle patterns
        self.platform_patterns = {
            "twitter": [
                "{firstname}{lastname}",
                "{firstname}.{lastname}",
                "{firstname}_{lastname}",
                "{firstname}-{lastname}",
                "{f}{lastname}",
                "{firstname}{l}",
                "{f}.{lastname}",
                "{lastname}{firstname}",
                "{lastname}.{firstname}",
                "{l}{firstname}",
                "{firstname}{middle_initial}{lastname}",
            ],
            "linkedin": [
                "{firstname}-{lastname}",
                "{firstname}.{lastname}",
                "{firstname}{lastname}",
                "{firstname}_{lastname}",
                "{f}{lastname}",
                "{firstname}{l}",
                "{f}.{lastname}",
                "{lastname}-{firstname}",
                "{lastname}.{firstname}",
                "{l}{firstname}",
            ],
            "github": [
                "{firstname}{lastname}",
                "{firstname}-{lastname}",
                "{firstname}.{lastname}",
                "{firstname}_{lastname}",
                "{f}{lastname}",
                "{firstname}{l}",
                "{f}-{lastname}",
                "{f}.{lastname}",
                "{lastname}{firstname}",
                "{lastname}-{firstname}",
                "{lastname}.{firstname}",
                "{l}{firstname}",
                "{firstname}{middle_initial}{lastname}",
            ],
            "instagram": [
                "{firstname}{lastname}",
                "{firstname}.{lastname}",
                "{firstname}_{lastname}",
                "{firstname}-{lastname}",
                "{f}{lastname}",
                "{firstname}{l}",
                "{f}.{lastname}",
                "{lastname}{firstname}",
                "{lastname}.{firstname}",
                "{l}{firstname}",
            ],
            "facebook": [
                "{firstname}.{lastname}",
                "{firstname}{lastname}",
                "{firstname}_{lastname}",
                "{firstname}-{lastname}",
                "{f}{lastname}",
                "{firstname}{l}",
                "{f}.{lastname}",
                "{lastname}.{firstname}",
                "{lastname}{firstname}",
                "{l}{firstname}",
            ],
            "tiktok": [
                "{firstname}{lastname}",
                "{firstname}.{lastname}",
                "{firstname}_{lastname}",
                "{firstname}-{lastname}",
                "{f}{lastname}",
                "{firstname}{l}",
                "{f}.{lastname}",
                "{lastname}{firstname}",
                "{lastname}.{firstname}",
                "{l}{firstname}",
            ],
            "youtube": [
                "{firstname}{lastname}",
                "{firstname}.{lastname}",
                "{firstname}_{lastname}",
                "{firstname}-{lastname}",
                "{f}{lastname}",
                "{firstname}{l}",
                "{f}.{lastname}",
                "{lastname}{firstname}",
                "{lastname}.{firstname}",
                "{l}{firstname}",
            ]
        }
    
    async def _generate(self, person: Person) -> Dict[str, Any]:
        """Generate social handle candidates"""
        if not person.name:
            return {"social_handles": []}
        
        # Extract name components
        name_parts = self._extract_name_parts(person.name)
        if not name_parts:
            return {"social_handles": []}
        
        # Generate handles for each platform
        all_handles = []
        for platform in self.platforms:
            platform_handles = self._generate_platform_handles(platform, name_parts)
            all_handles.extend(platform_handles)
        
        return {
            "social_handles": all_handles,
            "name_parts": name_parts,
            "platforms": self.platforms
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
    
    def _generate_platform_handles(self, platform: str, name_parts: Dict[str, str]) -> List[Dict[str, Any]]:
        """Generate handles for a specific platform"""
        patterns = self.platform_patterns.get(platform, [])
        handles = []
        
        for pattern in patterns:
            handle = self._apply_pattern(pattern, name_parts)
            if handle and self._is_valid_handle(handle, platform):
                handles.append({
                    "handle": handle,
                    "platform": platform,
                    "pattern": pattern,
                    "confidence": self._calculate_confidence(pattern, name_parts, platform)
                })
        
        return handles
    
    def _apply_pattern(self, pattern: str, name_parts: Dict[str, str]) -> str:
        """Apply pattern to name parts"""
        try:
            # Replace placeholders
            handle = pattern
            for key, value in name_parts.items():
                handle = handle.replace(f"{{{key}}}", value)
            
            # Clean up any remaining placeholders
            handle = re.sub(r'\{[^}]+\}', '', handle)
            handle = handle.replace('..', '.').replace('__', '_').replace('--', '-')
            
            # Clean up handle
            handle = re.sub(r'[^a-zA-Z0-9._-]', '', handle)
            handle = handle.strip('._-')
            
            return handle.lower()
        except Exception:
            return ""
    
    def _is_valid_handle(self, handle: str, platform: str) -> bool:
        """Check if handle is valid for platform"""
        if not handle:
            return False
        
        # Platform-specific validation
        if platform == "twitter":
            # Twitter: 1-15 characters, alphanumeric and underscore
            return bool(re.match(r'^[a-zA-Z0-9_]{1,15}$', handle))
        elif platform == "linkedin":
            # LinkedIn: 3-100 characters, alphanumeric, hyphen, underscore
            return bool(re.match(r'^[a-zA-Z0-9_-]{3,100}$', handle))
        elif platform == "github":
            # GitHub: 1-39 characters, alphanumeric and hyphen
            return bool(re.match(r'^[a-zA-Z0-9-]{1,39}$', handle))
        elif platform == "instagram":
            # Instagram: 1-30 characters, alphanumeric, period, underscore
            return bool(re.match(r'^[a-zA-Z0-9._]{1,30}$', handle))
        else:
            # Default: 1-50 characters, alphanumeric, period, underscore, hyphen
            return bool(re.match(r'^[a-zA-Z0-9._-]{1,50}$', handle))
    
    def _calculate_confidence(self, pattern: str, name_parts: Dict[str, str], platform: str) -> float:
        """Calculate confidence score for handle based on pattern and name parts"""
        # Base confidence
        confidence = 40.0
        
        # Boost confidence based on pattern complexity
        if "{firstname}" in pattern and "{lastname}" in pattern:
            confidence += 25
        elif "{firstname}" in pattern:
            confidence += 15
        
        # Boost confidence if we have good name parts
        if name_parts.get("firstname") and name_parts.get("lastname"):
            confidence += 20
        elif name_parts.get("firstname"):
            confidence += 10
        
        # Platform-specific confidence adjustments
        if platform == "twitter":
            # Twitter handles are often shorter and simpler
            if len(pattern.replace("{", "").replace("}", "")) < 10:
                confidence += 10
        elif platform == "linkedin":
            # LinkedIn handles often use hyphens
            if "-" in pattern:
                confidence += 5
        elif platform == "github":
            # GitHub handles often use hyphens
            if "-" in pattern:
                confidence += 5
        
        # Cap at 100
        return min(confidence, 100.0)
