from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


class ProcessingStatus(Enum):
    """Status of person processing"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Person:
    """Input person data from LinkedIn"""
    linkedin_url: str
    name: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None
    
    # Enriched fields
    emails: List[str] = field(default_factory=list)
    social_profiles: List[str] = field(default_factory=list)  # Keep as strings for backward compatibility
    websites: List[str] = field(default_factory=list)
    
    # Metadata
    id: Optional[str] = None
    status: ProcessingStatus = ProcessingStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def __hash__(self):
        return hash(self.linkedin_url)


@dataclass
class EmailResult:
    """Single email discovery result"""
    email: str
    source: str  # Which provider found it
    confidence: float  # 0-100
    verified: bool = False  # SMTP verified
    is_catch_all: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SocialProfileResult:
    """A generic result for a single social media profile discovery."""
    platform: str      # e.g., "twitter", "instagram", "linkedin", "github"
    handle: str        # The username or handle
    source: str        # Which component found it
    confidence: float  # 0-100
    url: str = ""      # The full URL to the profile
    name: str = ""     # Display name (optional)
    bio: str = ""      # Bio/description (optional)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EnrichmentResult:
    """Result from a single provider's scraping"""
    emails: List[EmailResult] = field(default_factory=list)
    social_profiles: List[SocialProfileResult] = field(default_factory=list)
    websites: List[str] = field(default_factory=list)
    
    # Metadata
    source: str = ""  # Provider name
    confidence: float = 0.0  # Overall confidence 0-100
    execution_time: float = 0.0  # Seconds
    error: Optional[str] = None
    raw_data: Dict[str, Any] = field(default_factory=dict)
    
    def is_successful(self) -> bool:
        """Check if enrichment found any data"""
        return bool(self.emails or self.social_profiles or self.websites)
    
    def get_best_email(self) -> Optional[EmailResult]:
        """Get highest confidence email"""
        if not self.emails:
            return None
        return max(self.emails, key=lambda x: x.confidence)
    
    def get_best_social_profile(self, platform: str = None) -> Optional[SocialProfileResult]:
        """Get highest confidence social profile, optionally filtered by platform"""
        if not self.social_profiles:
            return None
        
        if platform:
            platform_profiles = [p for p in self.social_profiles if p.platform.lower() == platform.lower()]
            if not platform_profiles:
                return None
            return max(platform_profiles, key=lambda x: x.confidence)
        
        return max(self.social_profiles, key=lambda x: x.confidence)


@dataclass
class AggregatedResult:
    """Final aggregated result for a person across all providers"""
    person: Person
    emails: List[EmailResult] = field(default_factory=list)
    social_profiles: List[SocialProfileResult] = field(default_factory=list)
    websites: List[str] = field(default_factory=list)
    
    # Tracking
    providers_run: List[str] = field(default_factory=list)
    total_confidence: float = 0.0
    processing_time: float = 0.0
    
    def get_best_email(self) -> Optional[EmailResult]:
        """Get highest confidence email across all providers"""
        if not self.emails:
            return None
        return max(self.emails, key=lambda x: x.confidence)
    
    def get_best_social_profile(self, platform: str = None) -> Optional[SocialProfileResult]:
        """Get highest confidence social profile across all providers, optionally filtered by platform"""
        if not self.social_profiles:
            return None
        
        if platform:
            platform_profiles = [p for p in self.social_profiles if p.platform.lower() == platform.lower()]
            if not platform_profiles:
                return None
            return max(platform_profiles, key=lambda x: x.confidence)
        
        return max(self.social_profiles, key=lambda x: x.confidence)
    
    def to_csv_row(self) -> Dict[str, Any]:
        """Convert to CSV row format"""
        best_email = self.get_best_email()
        best_twitter = self.get_best_social_profile("twitter")
        
        return {
            'linkedin_url': self.person.linkedin_url,
            'name': self.person.name or '',
            'company': self.person.company or '',
            'title': self.person.title or '',
            'email': best_email.email if best_email else '',
            'email_confidence': best_email.confidence if best_email else 0,
            'email_source': best_email.source if best_email else '',
            'twitter_handle': best_twitter.handle if best_twitter else '',
            'twitter_confidence': best_twitter.confidence if best_twitter else 0,
            'twitter_source': best_twitter.source if best_twitter else '',
            'websites': ';'.join(self.websites) if self.websites else '',
            'providers_run': ','.join(self.providers_run),
            'total_confidence': self.total_confidence,
        }


# Rich LinkedIn Profile Data Models

@dataclass
class Experience:
    """Work experience entry from LinkedIn profile"""
    title: str
    company_name: Optional[str] = None
    employment_type: Optional[str] = None
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: bool = False
    duration_years: Optional[int] = None
    duration_months: Optional[int] = None
    description: Optional[str] = None
    
    def __post_init__(self):
        """Set is_current based on end_date"""
        if self.end_date is None or self.end_date.lower() in ['present', 'current']:
            self.is_current = True


@dataclass
class Education:
    """Education entry from LinkedIn profile"""
    school: str
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    description: Optional[str] = None


@dataclass
class Skill:
    """Skill entry from LinkedIn profile"""
    name: str
    endorsements_count: int = 0


@dataclass
class LinkedInProfile:
    """Rich LinkedIn profile data extracted from HTML"""
    full_name: str
    headline: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    connections_count: Optional[int] = None
    profile_photo_url: Optional[str] = None
    
    # Professional data
    experience: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    skills: List[Skill] = field(default_factory=list)
    
    # Contact info
    emails: List[str] = field(default_factory=list)
    phone: Optional[str] = None
    websites: List[str] = field(default_factory=list)
    linkedin_url: Optional[str] = None
    
    # Social media
    social_profiles: List[str] = field(default_factory=list)  # Keep as strings for backward compatibility
    twitter_handles: List[str] = field(default_factory=list)  # Deprecated, use social_profiles
    instagram_handles: List[str] = field(default_factory=list)  # Deprecated, use social_profiles
    
    # Helper methods
    def get_current_company(self) -> Optional[str]:
        """Get current company from experience"""
        for exp in self.experience:
            if exp.is_current and exp.company_name:
                return exp.company_name
        return None
    
    def get_current_title(self) -> Optional[str]:
        """Get current job title from experience"""
        for exp in self.experience:
            if exp.is_current and exp.title:
                return exp.title
        return None
    
    def get_company_domains(self) -> List[str]:
        """Extract potential company domains for email generation"""
        domains = []
        for exp in self.experience:
            if exp.company_name:
                domains.extend(self._guess_company_domains(exp.company_name))
        return list(set(domains))
    
    def get_education_domains(self) -> List[str]:
        """Extract education email domains"""
        domains = []
        for edu in self.education:
            if edu.school:
                domains.extend(self._guess_edu_domains(edu.school))
        return list(set(domains))
    
    def get_technical_skills(self) -> List[str]:
        """Get technical skills (programming languages, tools, etc.)"""
        technical_keywords = [
            'python', 'javascript', 'java', 'c++', 'c#', 'go', 'rust', 'php', 'ruby',
            'react', 'angular', 'vue', 'node.js', 'django', 'flask', 'spring',
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform',
            'sql', 'mongodb', 'postgresql', 'mysql', 'redis',
            'git', 'github', 'gitlab', 'jenkins', 'ci/cd'
        ]
        
        technical_skills = []
        for skill in self.skills:
            if any(keyword in skill.name.lower() for keyword in technical_keywords):
                technical_skills.append(skill.name)
        
        return technical_skills
    
    def _guess_company_domains(self, company_name: str) -> List[str]:
        """Guess company domain from company name"""
        if not company_name:
            return []
        
        # Clean company name
        clean_name = company_name.lower().strip()
        clean_name = clean_name.replace(' inc', '').replace(' corp', '').replace(' ltd', '')
        clean_name = clean_name.replace(' llc', '').replace(' co', '').replace(' &', '')
        clean_name = clean_name.replace(' ', '').replace('-', '').replace('.', '')
        
        # Generate domain guesses
        domains = [
            f"{clean_name}.com",
            f"{clean_name}.org",
            f"{clean_name}.net",
            f"{clean_name}.io",
            f"{clean_name}.co",
        ]
        
        # Add variations for multi-word companies
        if ' ' in company_name:
            words = company_name.lower().split()
            if len(words) >= 2:
                # First word only
                domains.append(f"{words[0]}.com")
                # First letters
                initials = ''.join(word[0] for word in words)
                domains.append(f"{initials}.com")
        
        return domains
    
    def _guess_edu_domains(self, school_name: str) -> List[str]:
        """Guess education domain from school name"""
        if not school_name:
            return []
        
        # Common education domain patterns
        clean_name = school_name.lower().replace('university', '').replace('college', '')
        clean_name = clean_name.replace(' of ', '').replace(' the ', '').strip()
        clean_name = clean_name.replace(' ', '').replace('-', '')
        
        domains = [
            f"{clean_name}.edu",
            f"{clean_name}.ac.uk",  # UK universities
            f"{clean_name}.edu.au",  # Australian universities
        ]
        
        return domains
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'full_name': self.full_name,
            'headline': self.headline,
            'location': self.location,
            'summary': self.summary,
            'connections_count': self.connections_count,
            'profile_photo_url': self.profile_photo_url,
            'experience': [
                {
                    'title': exp.title,
                    'company_name': exp.company_name,
                    'employment_type': exp.employment_type,
                    'location': exp.location,
                    'start_date': exp.start_date,
                    'end_date': exp.end_date,
                    'is_current': exp.is_current,
                    'duration_years': exp.duration_years,
                    'duration_months': exp.duration_months,
                    'description': exp.description
                }
                for exp in self.experience
            ],
            'education': [
                {
                    'school': edu.school,
                    'degree': edu.degree,
                    'field_of_study': edu.field_of_study,
                    'start_year': edu.start_year,
                    'end_year': edu.end_year,
                    'description': edu.description
                }
                for edu in self.education
            ],
            'skills': [
                {
                    'name': skill.name,
                    'endorsements_count': skill.endorsements_count
                }
                for skill in self.skills
            ],
            'emails': self.emails,
            'phone': self.phone,
            'websites': self.websites,
            'linkedin_url': self.linkedin_url,
            'social_profiles': self.social_profiles,
            'twitter_handles': self.twitter_handles,
            'instagram_handles': self.instagram_handles
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LinkedInProfile':
        """Create LinkedInProfile from dictionary"""
        # Parse experience
        experience = [
            Experience(
                title=exp.get('title', ''),
                company_name=exp.get('company_name'),
                employment_type=exp.get('employment_type'),
                location=exp.get('location'),
                start_date=exp.get('start_date'),
                end_date=exp.get('end_date'),
                is_current=exp.get('is_current', False),
                duration_years=exp.get('duration_years'),
                duration_months=exp.get('duration_months'),
                description=exp.get('description')
            )
            for exp in data.get('experience', [])
        ]
        
        # Parse education
        education = [
            Education(
                school=edu.get('school', ''),
                degree=edu.get('degree'),
                field_of_study=edu.get('field_of_study'),
                start_year=edu.get('start_year'),
                end_year=edu.get('end_year'),
                description=edu.get('description')
            )
            for edu in data.get('education', [])
        ]
        
        # Parse skills
        skills = [
            Skill(
                name=skill.get('name', ''),
                endorsements_count=skill.get('endorsements_count', 0)
            )
            for skill in data.get('skills', [])
        ]
        
        return cls(
            full_name=data.get('full_name', ''),
            headline=data.get('headline'),
            location=data.get('location'),
            summary=data.get('summary'),
            connections_count=data.get('connections_count'),
            profile_photo_url=data.get('profile_photo_url'),
            experience=experience,
            education=education,
            skills=skills,
            emails=data.get('emails', []),
            phone=data.get('phone'),
            websites=data.get('websites', []),
            linkedin_url=data.get('linkedin_url'),
            social_profiles=data.get('social_profiles', []),
            twitter_handles=data.get('twitter_handles', []),
            instagram_handles=data.get('instagram_handles', [])
        )
