"""
LinkedIn Profile Generator

Generator that uses rich LinkedIn profile data to create better
email patterns, social handles, and search queries.
"""

from typing import List, Dict, Any, Optional
from core.generators.base import BaseGenerator
from core.models import Person, LinkedInProfile


class LinkedInProfileGenerator(BaseGenerator):
    """
    Generator that uses rich LinkedIn profile data to create better
    email patterns, social handles, and search queries.
    
    This generator looks for context['linkedin_profile'] and uses the
    structured profile data to generate more accurate candidates.
    """
    
    name = "linkedin_profile"
    description = "Generates candidates from LinkedIn profile data"
    
    def __init__(self, include_education_domains: bool = True, include_company_domains: bool = True):
        """
        Initialize LinkedIn profile generator.
        
        Args:
            include_education_domains: Whether to generate email patterns using education domains
            include_company_domains: Whether to generate email patterns using company domains
        """
        self.include_education_domains = include_education_domains
        self.include_company_domains = include_company_domains
    
    async def generate(self, person: Person, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate email patterns and search queries from LinkedIn profile.
        
        Looks for context['linkedin_profile'] to use rich data.
        
        Args:
            person: Person object to generate for
            context: Context containing LinkedInProfile data
            
        Returns:
            Dictionary with generated candidates
        """
        linkedin_profile = context.get('linkedin_profile')
        
        if not linkedin_profile:
            return {}
        
        generated = {
            'email_patterns': self._generate_email_patterns(linkedin_profile),
            'search_queries': self._generate_search_queries(linkedin_profile),
            'social_handles': self._generate_social_handles(linkedin_profile),
            'company_domains': linkedin_profile.get_company_domains(),
            'education_domains': linkedin_profile.get_education_domains(),
            'technical_skills': linkedin_profile.get_technical_skills()
        }
        
        return generated
    
    async def _generate(self, person: Person) -> Dict[str, Any]:
        """
        Generate candidates from person data.
        
        This method is called by the base class generate() method.
        It looks for linkedin_profile in context and generates candidates.
        """
        # This generator requires context with linkedin_profile
        # For now, return empty dict if no context available
        return {}
    
    def _generate_email_patterns(self, profile: LinkedInProfile) -> List[Dict[str, Any]]:
        """Generate email patterns using profile data."""
        patterns = []
        
        if not profile.full_name:
            return patterns
        
        # Parse name
        name_parts = profile.full_name.split()
        if len(name_parts) < 2:
            return patterns
        
        first_name = name_parts[0].lower()
        last_name = name_parts[-1].lower()
        first_initial = first_name[0]
        
        # Generate patterns for current company
        current_company = profile.get_current_company()
        if current_company and self.include_company_domains:
            company_domains = profile.get_company_domains()
            for domain in company_domains[:3]:  # Limit to top 3 domains
                patterns.extend([
                    {
                        'pattern': f"{first_name}.{last_name}@{domain}",
                        'confidence': 90,
                        'source': 'linkedin_profile_company',
                        'domain': domain,
                        'company': current_company
                    },
                    {
                        'pattern': f"{first_initial}{last_name}@{domain}",
                        'confidence': 85,
                        'source': 'linkedin_profile_company',
                        'domain': domain,
                        'company': current_company
                    },
                    {
                        'pattern': f"{first_name}@{domain}",
                        'confidence': 80,
                        'source': 'linkedin_profile_company',
                        'domain': domain,
                        'company': current_company
                    }
                ])
        
        # Generate patterns for education domains
        if self.include_education_domains:
            education_domains = profile.get_education_domains()
            for domain in education_domains[:2]:  # Limit to top 2 domains
                patterns.append({
                    'pattern': f"{first_name}.{last_name}@{domain}",
                    'confidence': 75,
                    'source': 'linkedin_profile_education',
                    'domain': domain,
                    'school': profile.education[0].school if profile.education else None
                })
        
        # Generate patterns for all companies (not just current)
        if self.include_company_domains:
            all_company_domains = set()
            for exp in profile.experience:
                if exp.company_name:
                    all_company_domains.update(profile._guess_company_domains(exp.company_name))
            
            # Add patterns for other companies (lower confidence)
            for domain in list(all_company_domains)[:5]:  # Limit to 5 domains
                if domain not in [p.get('domain') for p in patterns]:
                    patterns.append({
                        'pattern': f"{first_name}.{last_name}@{domain}",
                        'confidence': 70,
                        'source': 'linkedin_profile_all_companies',
                        'domain': domain
                    })
        
        return patterns
    
    def _generate_search_queries(self, profile: LinkedInProfile) -> List[Dict[str, Any]]:
        """Generate search queries using rich profile context."""
        queries = []
        
        if not profile.full_name:
            return queries
        
        # Query with current company
        current_company = profile.get_current_company()
        if current_company:
            queries.append({
                'query': f'"{profile.full_name}" "{current_company}" email contact',
                'confidence': 90,
                'source': 'linkedin_profile_company',
                'company': current_company
            })
            
            # Add more specific queries for current company
            queries.append({
                'query': f'"{profile.full_name}" "{current_company}" contact information',
                'confidence': 85,
                'source': 'linkedin_profile_company',
                'company': current_company
            })
        
        # Query with education
        if profile.education:
            edu = profile.education[0]  # Use most recent education
            queries.append({
                'query': f'"{profile.full_name}" "{edu.school}" email',
                'confidence': 80,
                'source': 'linkedin_profile_education',
                'school': edu.school
            })
        
        # Query with skills for GitHub/technical profiles
        technical_skills = profile.get_technical_skills()
        if technical_skills:
            # GitHub query
            queries.append({
                'query': f'"{profile.full_name}" github profile',
                'confidence': 85,
                'source': 'linkedin_profile_skills',
                'skills': technical_skills[:3]  # Top 3 technical skills
            })
            
            # Stack Overflow query
            queries.append({
                'query': f'"{profile.full_name}" stackoverflow profile',
                'confidence': 80,
                'source': 'linkedin_profile_skills',
                'skills': technical_skills[:3]
            })
        
        # Query with location
        if profile.location:
            queries.append({
                'query': f'"{profile.full_name}" "{profile.location}" email contact',
                'confidence': 75,
                'source': 'linkedin_profile_location',
                'location': profile.location
            })
        
        # Query with headline/title
        if profile.headline:
            queries.append({
                'query': f'"{profile.full_name}" "{profile.headline}" email',
                'confidence': 80,
                'source': 'linkedin_profile_headline',
                'headline': profile.headline
            })
        
        # General professional query
        queries.append({
            'query': f'"{profile.full_name}" professional email contact',
            'confidence': 70,
            'source': 'linkedin_profile_general'
        })
        
        return queries
    
    def _generate_social_handles(self, profile: LinkedInProfile) -> List[Dict[str, Any]]:
        """Generate social media handle candidates."""
        handles = []
        
        if not profile.full_name:
            return handles
        
        # Parse name for handle generation
        name_parts = profile.full_name.split()
        first_name = name_parts[0].lower()
        last_name = name_parts[-1].lower() if len(name_parts) > 1 else ""
        full_name = profile.full_name.lower().replace(' ', '')
        
        # Generate Twitter handle candidates
        twitter_candidates = [
            f"{first_name}{last_name}",
            f"{first_name}_{last_name}",
            f"{first_name}.{last_name}",
            f"{first_name[0]}{last_name}",
            full_name
        ]
        
        for handle in twitter_candidates:
            if handle and len(handle) >= 3:  # Twitter minimum length
                handles.append({
                    'platform': 'twitter',
                    'handle': handle,
                    'confidence': 85 if handle == f"{first_name}{last_name}" else 70,
                    'source': 'linkedin_profile_generated',
                    'url': f"https://twitter.com/{handle}"
                })
        
        # Generate Instagram handle candidates
        instagram_candidates = [
            f"{first_name}{last_name}",
            f"{first_name}_{last_name}",
            f"{first_name}.{last_name}",
            full_name
        ]
        
        for handle in instagram_candidates:
            if handle and len(handle) >= 3:
                handles.append({
                    'platform': 'instagram',
                    'handle': handle,
                    'confidence': 85 if handle == f"{first_name}{last_name}" else 70,
                    'source': 'linkedin_profile_generated',
                    'url': f"https://instagram.com/{handle}"
                })
        
        # Generate GitHub handle candidates (for technical profiles)
        technical_skills = profile.get_technical_skills()
        if technical_skills:
            github_candidates = [
                f"{first_name}{last_name}",
                f"{first_name}-{last_name}",
                f"{first_name}_{last_name}",
                full_name
            ]
            
            for handle in github_candidates:
                if handle and len(handle) >= 3:
                    handles.append({
                        'platform': 'github',
                        'handle': handle,
                        'confidence': 80,
                        'source': 'linkedin_profile_technical',
                        'url': f"https://github.com/{handle}",
                        'skills': technical_skills[:3]
                    })
        
        return handles
    
    def can_generate(self, person: Person) -> bool:
        """Check if this generator can generate for the person."""
        # This generator requires LinkedIn profile data in context
        # The actual check happens in the generate method
        return True

