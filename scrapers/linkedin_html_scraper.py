"""
LinkedIn HTML Scraper using crawl4ai

Extracts comprehensive profile data from LinkedIn HTML files (exported via SingleFile).
Inherits from BaseScraper to integrate with the Flow system.
"""

import asyncio
import json
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

from crawl4ai import (
    AsyncWebCrawler,
    CrawlerRunConfig,
    JsonCssExtractionStrategy,
    RegexExtractionStrategy,
    CacheMode,
)

from core.base_scraper import BaseScraper
from core.models import Person, EnrichmentResult


class LinkedInHTMLScraper(BaseScraper):
    """
    LinkedIn profile scraper for SingleFile HTML exports.
    
    Uses crawl4ai for robust CSS-based extraction of:
    - Personal info (name, headline, location, photo)
    - Experience, education, skills
    - Contact info (emails, phone, websites)
    - Social media (X, Instagram)
    
    Context parameters:
        html_file (str): Path to HTML file
        html_content (str): Direct HTML content (alternative to file)
    """
    
    name = "linkedin_html"
    description = "LinkedIn profile scraper for SingleFile HTML exports"
    type = "direct"
    
    def __init__(self):
        """Initialize the scraper."""
        super().__init__()
    
    async def _scrape(self, person: Person, raw_data: Dict[str, Any]) -> EnrichmentResult:
        """
        Extract profile data from LinkedIn HTML.
        
        Args:
            person: Person object
            raw_data: Must contain either 'html_file' or 'html_content'
            
        Returns:
            EnrichmentResult with emails, x_handles, websites, and full profile in raw_data
        """
        try:
            # Get HTML content
            html_content = await self._get_html_content(raw_data)
            if not html_content:
                return self.create_result(error="No HTML content provided in raw_data")
            
            # Extract profile data
            profile_data = await self._extract_detailed_profile(html_content)
            if not profile_data:
                return self.create_result(error="Failed to extract profile data")
            
            # Extract emails and social media
            social_data = await self._extract_emails_and_social_media(html_content)
            
            # Merge social data into profile
            profile_data['emails'] = social_data.get('emails', [])
            profile_data['twitter'] = social_data.get('twitter', [])
            profile_data['instagram'] = social_data.get('instagram', [])
            
            # Convert to EnrichmentResult
            return self._convert_to_enrichment_result(profile_data)
            
        except Exception as e:
            return self.create_result(error=f"Scraping failed: {str(e)}")
    
    async def _get_html_content(self, context: Dict[str, Any]) -> Optional[str]:
        """Get HTML content from context (file or direct content)."""
        if 'html_content' in context:
            return context['html_content']
        
        if 'html_file' in context:
            html_path = Path(context['html_file'])
            if html_path.exists():
                return html_path.read_text(encoding='utf-8')
        
        return None
    
    async def _extract_detailed_profile(self, html_content: str) -> Optional[Dict]:
        """Extract detailed profile using CSS selectors."""
        raw_html_input = f"raw://{html_content}"
        
        schema = self._build_robust_non_llm_schema()
        css_strategy = JsonCssExtractionStrategy(schema, verbose=False)
        
        run_config = CrawlerRunConfig(
            excluded_tags=["script", "style", "nav", "header", "footer"],
            extraction_strategy=css_strategy,
            cache_mode=CacheMode.BYPASS,
        )
        
        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(raw_html_input, config=run_config)
        
        if result.success and result.extracted_content:
            try:
                raw_data = json.loads(result.extracted_content)
                if raw_data and raw_data[0]:
                    return self._post_process_data(raw_data[0])
            except (json.JSONDecodeError, IndexError):
                pass
        
        return None
    
    async def _extract_emails_and_social_media(self, html_content: str) -> Dict[str, List[str]]:
        """Extract emails and social media handles using regex and CSS selectors."""
        raw_html_input = f"raw://{html_content}"
        results = {"emails": [], "twitter": [], "instagram": []}
        
        # Extract Emails with Regex
        regex_strategy = RegexExtractionStrategy(pattern=RegexExtractionStrategy.Email)
        run_config_regex = CrawlerRunConfig(
            extraction_strategy=regex_strategy, cache_mode=CacheMode.BYPASS
        )
        
        async with AsyncWebCrawler() as crawler:
            result_regex = await crawler.arun(raw_html_input, config=run_config_regex)
        
        if result_regex.success and result_regex.extracted_content:
            try:
                email_matches = json.loads(result_regex.extracted_content)
                # Clean emails by stripping trailing punctuation
                unique_emails = {self._clean_email(match["value"]) for match in email_matches}
                # Remove any empty strings that may result from cleaning
                results["emails"] = [email for email in unique_emails if email]
            except (json.JSONDecodeError, KeyError):
                pass
        
        # Extract Social Media Links with CSS Selectors
        social_media_schema = {
            "name": "SocialMediaLinks",
            "baseSelector": "body",
            "isSingle": False,
            "fields": [
                {
                    "name": "twitter_links",
                    "selector": "a[href*='twitter.com'], a[href*='x.com']",
                    "type": "attribute",
                    "attribute": "href",
                },
                {
                    "name": "instagram_links",
                    "selector": "a[href*='instagram.com']",
                    "type": "attribute",
                    "attribute": "href",
                },
            ],
        }
        
        social_media_strategy = JsonCssExtractionStrategy(social_media_schema)
        run_config_social = CrawlerRunConfig(
            extraction_strategy=social_media_strategy, cache_mode=CacheMode.BYPASS
        )
        
        async with AsyncWebCrawler() as crawler:
            result_social = await crawler.arun(raw_html_input, config=run_config_social)
        
        if result_social.success and result_social.extracted_content:
            try:
                social_data = json.loads(result_social.extracted_content)
                if social_data and len(social_data) > 0:
                    data = social_data[0]
                    
                    # Extract X (Twitter) handles
                    x_links = data.get("twitter_links", [])  # Keep field name for compatibility
                    if isinstance(x_links, str):
                        x_links = [x_links]
                    for url in x_links:
                        if url:
                            x_match = re.search(
                                r"(?:x\.com/|twitter\.com/)([a-zA-Z0-9_]+)", url
                            )
                            if x_match:
                                results["twitter"].append(x_match.group(1))
                    
                    # Extract Instagram handles
                    instagram_links = data.get("instagram_links", [])
                    if isinstance(instagram_links, str):
                        instagram_links = [instagram_links]
                    for url in instagram_links:
                        if url:
                            instagram_match = re.search(r"instagram\.com/([a-zA-Z0-9._]+)", url)
                            if instagram_match:
                                results["instagram"].append(instagram_match.group(1))
            except (json.JSONDecodeError, KeyError, IndexError):
                pass
        
        # Remove duplicates
        results["twitter"] = list(set(results["twitter"]))
        results["instagram"] = list(set(results["instagram"]))
        
        return results
    
    def _build_robust_non_llm_schema(self) -> Dict:
        """Build CSS selector schema for detailed extraction."""
        return {
            "name": "LinkedInProfileComprehensive",
            "baseSelector": "body",
            "isSingle": True,
            "fields": [
                # Core Identity
                {
                    "name": "full_name",
                    "selector": "main h1",
                    "type": "text",
                },
                {
                    "name": "headline",
                    "selector": "main .text-body-medium.break-words",
                    "type": "text",
                },
                {
                    "name": "location",
                    "selector": "main span.text-body-small.inline.t-black--light.break-words",
                    "type": "text",
                },
                {
                    "name": "connections_info",
                    "selector": "main ul.pv-top-card--list-bullet span, main .pvs-header__subtitle span.t-black--light",
                    "type": "text",
                },
                {
                    "name": "profile_photo_url",
                    "selector": "img.pv-top-card-profile-picture__image, button img.ivm-view-attr__img--centered",
                    "type": "attribute",
                    "attribute": "src",
                },
                # About Section
                {
                    "name": "summary",
                    "selector": "div[id*='about'] ~ div .pv-shared-text-with-see-more span[aria-hidden='true']",
                    "type": "text",
                },
                # Experience Section
                {
                    "name": "experience",
                    "selector": "div[id*='experience'] ~ div ul > li.artdeco-list__item",
                    "type": "nested_list",
                    "fields": [
                        {
                            "name": "title",
                            "selector": ".display-flex.align-items-center.mr1.t-bold span[aria-hidden='true']",
                            "type": "text",
                        },
                        {
                            "name": "company_and_type_raw",
                            "selector": "span.t-14.t-normal span[aria-hidden='true']",
                            "type": "text",
                        },
                        {
                            "name": "dates_and_duration_raw",
                            "selector": "span.t-14.t-normal.t-black--light span[aria-hidden='true']",
                            "type": "text",
                        },
                        {
                            "name": "location",
                            "selector": "span.t-14.t-normal.t-black--light ~ span.t-14.t-normal.t-black--light span[aria-hidden='true']",
                            "type": "text",
                        },
                    ],
                },
                # Education Section
                {
                    "name": "education",
                    "selector": "div[id*='education'] ~ div ul.pvs-list > li.artdeco-list__item",
                    "type": "nested_list",
                    "fields": [
                        {
                            "name": "school",
                            "selector": ".display-flex.align-items-center.mr1 span[aria-hidden='true']",
                            "type": "text",
                        },
                        {
                            "name": "degree_and_field_raw",
                            "selector": "span.t-14.t-normal > span[aria-hidden='true']",
                            "type": "text",
                        },
                        {
                            "name": "dates",
                            "selector": "span.t-14.t-normal.t-black--light > span[aria-hidden='true']",
                            "type": "text",
                        },
                    ],
                },
                # Skills Section
                {
                    "name": "skills",
                    "selector": "div[id*='skills'] ~ div ul.pvs-list > li.artdeco-list__item",
                    "type": "nested_list",
                    "fields": [
                        {
                            "name": "name",
                            "selector": ".display-flex.align-items-center.mr1.t-bold span[aria-hidden='true']",
                            "type": "text",
                        },
                        {
                            "name": "endorsements_count",
                            "selector": ".display-flex.align-items-center.t-14.t-normal.t-black--light span[aria-hidden='true']",
                            "type": "text",
                        },
                    ],
                },
                # Contact Info
                {
                    "name": "contact_info_sections",
                    "selector": "section.pv-contact-info__contact-type",
                    "type": "nested_list",
                    "fields": [
                        {"name": "type_header", "selector": "h3", "type": "text"},
                        {"name": "value", "selector": "div, a", "type": "text"},
                        {
                            "name": "link",
                            "selector": "a",
                            "type": "attribute",
                            "attribute": "href",
                        },
                    ],
                },
            ],
        }
    
    def _post_process_data(self, data: Dict) -> Dict:
        """Enhanced post-processing with better parsing and structuring."""
        
        # Process connections count
        if data.get("connections_info"):
            data["connections_count"] = self._extract_connections_count(data["connections_info"])
        
        # Process Experience
        if data.get("experience"):
            cleaned_experience = []
            for exp in data["experience"]:
                if not exp.get("title"):
                    continue
                
                # Parse company name
                if exp.get("company_and_type_raw"):
                    company_text = self._clean_text(exp["company_and_type_raw"])
                    parts = company_text.split("·")
                    exp["company_name"] = parts[0].strip()
                    if len(parts) > 1 and not exp.get("employment_type"):
                        exp["employment_type"] = parts[1].strip()
                
                # Parse duration
                if exp.get("dates_and_duration_raw"):
                    duration_text = self._clean_text(exp["dates_and_duration_raw"])
                    date_part = (
                        duration_text.split("·")[0].strip()
                        if "·" in duration_text
                        else duration_text
                    )
                    exp["date_range"] = self._parse_date_range(date_part)
                    
                    duration_part = (
                        duration_text.split("·")[1].strip()
                        if "·" in duration_text
                        else None
                    )
                    if duration_part:
                        exp["duration_parsed"] = self._parse_duration(duration_part)
                
                cleaned_experience.append(exp)
            
            data["experience"] = cleaned_experience
        
        # Process Education
        if data.get("education"):
            cleaned_education = []
            for edu in data["education"]:
                if edu.get("school"):
                    cleaned_education.append(edu)
            data["education"] = cleaned_education
        
        # Process Skills
        if data.get("skills"):
            cleaned_skills = []
            for skill in data["skills"]:
                if not skill.get("name"):
                    continue
                
                if skill.get("endorsements_count"):
                    endorsements_text = self._clean_text(skill["endorsements_count"])
                    match = re.search(r"(\d+)", endorsements_text)
                    skill["endorsements_count"] = int(match.group(1)) if match else 0
                else:
                    skill["endorsements_count"] = 0
                cleaned_skills.append(skill)
            data["skills"] = cleaned_skills
        
        # Extract structured contact info
        contact_info = {
            "email": None,
            "phone": None,
            "websites": [],
            "social_links": {},
            "linkedin_url": None,
        }
        
        if data.get("contact_info_sections"):
            for section in data["contact_info_sections"]:
                link = section.get("link", "")
                if "mailto:" in link:
                    contact_info["email"] = self._clean_email(link.replace("mailto:", ""))
                elif "tel:" in link:
                    contact_info["phone"] = link.replace("tel:", "").strip()
                elif link and ("http" in link):
                    if "linkedin.com/in/" in link:
                        contact_info["linkedin_url"] = link
                    else:
                        contact_info["websites"].append(link)
            
            del data["contact_info_sections"]
        
        data["contact_info"] = contact_info
        
        return data
    
    def _extract_connections_count(self, connections_text: str) -> Optional[int]:
        """Extract numeric connection count from text like '500+ connections'."""
        if not connections_text:
            return None
        match = re.search(r"(\d+)\+?\s*connection", connections_text.lower())
        if match:
            return int(match.group(1))
        return None
    
    def _parse_duration(self, duration_str: str) -> Dict[str, Any]:
        """Parse duration strings like '2 yrs 3 mos' into structured data."""
        if not duration_str:
            return {"years": None, "months": None}
        years = months = None
        year_match = re.search(r"(\d+)\s*yr", duration_str)
        month_match = re.search(r"(\d+)\s*mo", duration_str)
        if year_match:
            years = int(year_match.group(1))
        if month_match:
            months = int(month_match.group(1))
        return {"years": years, "months": months, "original": duration_str}
    
    def _parse_date_range(self, date_str: str) -> Dict[str, Any]:
        """Parse date ranges like 'Jan 2020 - Dec 2023' or 'Jan 2020 - Present'."""
        if not date_str:
            return {"start_date": None, "end_date": None, "is_current": False}
        is_current = "present" in date_str.lower()
        parts = date_str.split("-")
        return {
            "start_date": parts[0].strip() if parts else None,
            "end_date": parts[1].strip() if len(parts) > 1 and not is_current else None,
            "is_current": is_current,
            "original": date_str,
        }
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        text = re.sub(r"\s+", " ", text)
        return text.strip()
    
    def _clean_email(self, email: str) -> str:
        """Clean email by removing trailing punctuation and whitespace."""
        if not email:
            return ""
        # Strip whitespace
        email = email.strip()
        # Remove common trailing punctuation (., ,, ;, :, !, ?, etc.)
        email = re.sub(r'[.,;:!?]+$', '', email)
        return email.strip()
    
    def _convert_to_enrichment_result(self, profile_data: Dict) -> EnrichmentResult:
        """Convert profile data to EnrichmentResult format."""
        
        # Extract emails
        emails = []
        for email in profile_data.get('emails', []):
            emails.append(self.create_email_result(
                email=email,
                source=self.name,
                confidence=70.0,  # Base confidence for extracted emails
                verified=False
            ))
        
        # Add contact info email if present
        contact_email = profile_data.get('contact_info', {}).get('email')
        if contact_email and contact_email not in [e.email for e in emails]:
            emails.append(self.create_email_result(
                email=contact_email,
                source=self.name,
                confidence=80.0,  # Higher confidence for contact section
                verified=False
            ))
        
        # Extract social profiles
        social_profiles = []
        for handle in profile_data.get('twitter', []):
            social_profiles.append(self.create_social_profile_result(
                platform="x",
                handle=handle,
                source=self.name,
                confidence=75.0,
                url=f"https://x.com/{handle}"
            ))
        
        # Extract Instagram handles
        for handle in profile_data.get('instagram', []):
            social_profiles.append(self.create_social_profile_result(
                platform="instagram",
                handle=handle,
                source=self.name,
                confidence=75.0,
                url=f"https://instagram.com/{handle}"
            ))
        
        # Extract websites
        websites = []
        websites.extend(profile_data.get('contact_info', {}).get('websites', []))
        
        # Calculate overall confidence based on data completeness
        confidence = self._calculate_confidence(profile_data, emails, social_profiles)
        
        return self.create_result(
            emails=emails,
            social_profiles=social_profiles,
            websites=websites,
            confidence=confidence,
            raw_data=profile_data
        )
    
    def _calculate_confidence(self, profile_data: Dict, emails: List, social_profiles: List) -> float:
        """Calculate confidence score based on data completeness."""
        score = 0.0
        
        # Basic profile data
        if profile_data.get('full_name'):
            score += 10
        if profile_data.get('headline'):
            score += 5
        if profile_data.get('location'):
            score += 5
        
        # Professional data
        if profile_data.get('experience') and len(profile_data['experience']) > 0:
            score += 20
        if profile_data.get('education') and len(profile_data['education']) > 0:
            score += 10
        if profile_data.get('skills') and len(profile_data['skills']) > 0:
            score += 10
        
        # Contact data
        if emails:
            score += 25
        if social_profiles:
            score += 10
        if profile_data.get('contact_info', {}).get('websites'):
            score += 5
        
        return min(100.0, score)
    
    def can_handle(self, person: Person) -> bool:
        """This scraper can handle any person if HTML context is provided."""
        return True

