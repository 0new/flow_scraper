"""
LinkedIn HTML Utilities

Helper functions for LinkedIn HTML file processing, validation, and data extraction.
Provides reusable utilities for file discovery, HTML validation, and profile parsing.
"""

import re
import json
from pathlib import Path
from typing import List, Dict, Any, Optional


def find_html_files(directory: Path) -> List[Path]:
    """
    Find all HTML files in a directory.
    
    Args:
        directory: Directory to search for HTML files
        
    Returns:
        List of Path objects for found HTML files
    """
    if not directory.exists() or not directory.is_dir():
        return []
    
    html_files = []
    for pattern in ["*.html", "*.htm"]:
        html_files.extend(directory.glob(pattern))
    
    return sorted(html_files)


def validate_linkedin_html(html_content: str) -> bool:
    """
    Validate that HTML content appears to be from a LinkedIn profile.
    
    Args:
        html_content: HTML content to validate
        
    Returns:
        True if content appears to be a LinkedIn profile, False otherwise
    """
    if not html_content or len(html_content.strip()) < 100:
        return False
    
    # Check for LinkedIn-specific elements
    linkedin_indicators = [
        "linkedin.com",
        "linkedin-profile",
        "pv-top-card",
        "artdeco-list__item",
        "text-heading-xlarge",
        "text-body-medium",
        "experience",
        "education",
        "skills"
    ]
    
    found_indicators = sum(1 for indicator in linkedin_indicators if indicator in html_content.lower())
    
    # Require at least 3 LinkedIn-specific indicators
    return found_indicators >= 3


def extract_profile_name_from_html(html_content: str) -> Optional[str]:
    """
    Extract the profile name from HTML content.
    
    Args:
        html_content: HTML content to parse
        
    Returns:
        Extracted name or None if not found
    """
    # Try multiple selectors for name extraction
    name_patterns = [
        r'<h1[^>]*class="[^"]*text-heading-xlarge[^"]*"[^>]*>([^<]+)</h1>',
        r'<h1[^>]*>([^<]+)</h1>',
        r'<title>([^|]+)\s*\|',
        r'"name":\s*"([^"]+)"'
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            name = clean_text(match.group(1))
            if name and len(name) > 1:
                return name
    
    return None


def extract_linkedin_url_from_html(html_content: str) -> Optional[str]:
    """
    Extract LinkedIn profile URL from HTML content.
    
    Args:
        html_content: HTML content to parse
        
    Returns:
        LinkedIn profile URL or None if not found
    """
    # Look for canonical URL or og:url
    url_patterns = [
        r'<link[^>]*rel="canonical"[^>]*href="([^"]*linkedin\.com/in/[^"]*)"',
        r'<meta[^>]*property="og:url"[^>]*content="([^"]*linkedin\.com/in/[^"]*)"',
        r'linkedin\.com/in/([a-zA-Z0-9-]+)'
    ]
    
    for pattern in url_patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            url = match.group(1)
            if not url.startswith('http'):
                url = f"https://www.linkedin.com/in/{url}"
            return url
    
    return None


def clean_text(text: str) -> str:
    """
    Clean and normalize text by removing extra whitespace and special characters.
    
    Args:
        text: Text to clean
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove common HTML entities
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    
    return text.strip()


def parse_date_range(date_str: str) -> Dict[str, Optional[str]]:
    """
    Parse date ranges like 'Jan 2020 - Dec 2023' or 'Jan 2020 - Present'.
    
    Args:
        date_str: Date range string to parse
        
    Returns:
        Dictionary with start_date, end_date, is_current, and original
    """
    if not date_str:
        return {"start_date": None, "end_date": None, "is_current": False, "original": date_str}
    
    is_current = "present" in date_str.lower()
    parts = date_str.split("-")
    
    return {
        "start_date": parts[0].strip() if parts else None,
        "end_date": parts[1].strip() if len(parts) > 1 and not is_current else None,
        "is_current": is_current,
        "original": date_str,
    }


def parse_duration(duration_str: str) -> Dict[str, Optional[int]]:
    """
    Parse duration strings like '2 yrs 3 mos' into structured data.
    
    Args:
        duration_str: Duration string to parse
        
    Returns:
        Dictionary with years, months, and original
    """
    if not duration_str:
        return {"years": None, "months": None, "original": duration_str}
    
    years = months = None
    year_match = re.search(r"(\d+)\s*yr", duration_str)
    month_match = re.search(r"(\d+)\s*mo", duration_str)
    
    if year_match:
        years = int(year_match.group(1))
    if month_match:
        months = int(month_match.group(1))
    
    return {"years": years, "months": months, "original": duration_str}


def extract_connections_count(connections_text: str) -> Optional[int]:
    """
    Extract numeric connection count from text like '500+ connections'.
    
    Args:
        connections_text: Text containing connection count
        
    Returns:
        Numeric connection count or None if not found
    """
    if not connections_text:
        return None
    
    match = re.search(r"(\d+)\+?\s*connection", connections_text.lower())
    return int(match.group(1)) if match else None


def extract_email_from_text(text: str) -> List[str]:
    """
    Extract email addresses from text using regex.
    
    Args:
        text: Text to search for emails
        
    Returns:
        List of found email addresses
    """
    if not text:
        return []
    
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, text)
    
    # Remove duplicates and convert to lowercase
    unique_emails = list(set(email.lower() for email in emails))
    return unique_emails


def extract_social_handles(text: str) -> Dict[str, List[str]]:
    """
    Extract social media handles from text.
    
    Args:
        text: Text to search for social handles
        
    Returns:
        Dictionary with 'twitter' and 'instagram' lists (twitter key represents X.com handles)
    """
    if not text:
        return {"twitter": [], "instagram": []}
    
    results = {"twitter": [], "instagram": []}
    
    # Extract X handles
    twitter_patterns = [
        r'twitter\.com/([a-zA-Z0-9_]+)',
        r'x\.com/([a-zA-Z0-9_]+)',
        r'@([a-zA-Z0-9_]+)'
    ]
    
    for pattern in twitter_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        results["twitter"].extend(matches)
    
    # Extract Instagram handles
    instagram_patterns = [
        r'instagram\.com/([a-zA-Z0-9._]+)',
        r'@([a-zA-Z0-9._]+)'
    ]
    
    for pattern in instagram_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        results["instagram"].extend(matches)
    
    # Remove duplicates
    results["twitter"] = list(set(results["twitter"]))
    results["instagram"] = list(set(results["instagram"]))
    
    return results


def validate_email(email: str) -> bool:
    """
    Validate email format using regex.
    
    Args:
        email: Email address to validate
        
    Returns:
        True if email format is valid, False otherwise
    """
    if not email:
        return False
    
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def get_file_info(file_path: Path) -> Dict[str, Any]:
    """
    Get information about an HTML file.
    
    Args:
        file_path: Path to HTML file
        
    Returns:
        Dictionary with file information
    """
    if not file_path.exists():
        return {"exists": False, "error": "File not found"}
    
    try:
        stat = file_path.stat()
        return {
            "exists": True,
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "modified_time": stat.st_mtime,
            "extension": file_path.suffix.lower(),
            "name": file_path.name,
            "stem": file_path.stem
        }
    except Exception as e:
        return {"exists": True, "error": str(e)}


def create_person_from_html(html_content: str, linkedin_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Create a basic Person-like dictionary from HTML content.
    
    Args:
        html_content: HTML content to parse
        linkedin_url: Optional LinkedIn URL
        
    Returns:
        Dictionary with person data or None if extraction fails
    """
    if not validate_linkedin_html(html_content):
        return None
    
    # Extract basic information
    name = extract_profile_name_from_html(html_content)
    if not name:
        return None
    
    # Extract LinkedIn URL if not provided
    if not linkedin_url:
        linkedin_url = extract_linkedin_url_from_html(html_content)
    
    # Extract emails
    emails = extract_email_from_text(html_content)
    
    # Extract social handles
    social = extract_social_handles(html_content)
    
    return {
        "name": name,
        "linkedin_url": linkedin_url,
        "emails": emails,
        "x_handles": social["twitter"],  # Note: internal key is "twitter" for backwards compatibility
        "instagram_handles": social["instagram"]
    }


# LinkedInProfile JSON Utilities

def save_linkedin_profile_json(profile: 'LinkedInProfile', output_path: Path) -> None:
    """
    Save LinkedInProfile to JSON file.
    
    Args:
        profile: LinkedInProfile object to save
        output_path: Path where to save the JSON file
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(profile.to_dict(), f, indent=2, ensure_ascii=False)
    except Exception as e:
        raise Exception(f"Failed to save LinkedInProfile to {output_path}: {e}")


def load_linkedin_profile_json(json_path: Path) -> 'LinkedInProfile':
    """
    Load LinkedInProfile from JSON file.
    
    Args:
        json_path: Path to the JSON file
        
    Returns:
        LinkedInProfile object
    """
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Import here to avoid circular imports
        from core.models import LinkedInProfile
        return LinkedInProfile.from_dict(data)
    except Exception as e:
        raise Exception(f"Failed to load LinkedInProfile from {json_path}: {e}")


def convert_html_to_profile_json(html_file: Path, json_output: Path) -> 'LinkedInProfile':
    """
    Convert LinkedIn HTML file to structured profile JSON.
    
    Args:
        html_file: Path to LinkedIn HTML file
        json_output: Path where to save the JSON file
        
    Returns:
        LinkedInProfile object
    """
    try:
        # Import here to avoid circular imports
        from scrapers.linkedin_html_scraper import LinkedInHTMLScraper
        from core.models import Person
        
        # Initialize scraper
        scraper = LinkedInHTMLScraper(store_in_context=True)
        
        # Create person
        person = Person(linkedin_url="unknown", name="Unknown")
        
        # Context for HTML file
        context = {
            'html_file': str(html_file),
            'mode': 'detailed'
        }
        
        # Run scraper (this will populate context['linkedin_profile'])
        result = scraper.scrape(person, context)
        
        if result.error:
            raise Exception(f"Scraping failed: {result.error}")
        
        # Get LinkedInProfile from context
        linkedin_profile = context.get('linkedin_profile')
        if not linkedin_profile:
            raise Exception("No LinkedInProfile found in context after scraping")
        
        # Save to JSON
        save_linkedin_profile_json(linkedin_profile, json_output)
        
        return linkedin_profile
        
    except Exception as e:
        raise Exception(f"Failed to convert HTML to profile JSON: {e}")


def batch_convert_html_to_json(html_directory: Path, json_directory: Path) -> List[Dict[str, Any]]:
    """
    Convert multiple HTML files to JSON profiles in batch.
    
    Args:
        html_directory: Directory containing HTML files
        json_directory: Directory where to save JSON files
        
    Returns:
        List of conversion results
    """
    results = []
    
    # Create output directory if it doesn't exist
    json_directory.mkdir(parents=True, exist_ok=True)
    
    # Find HTML files
    html_files = find_html_files(html_directory)
    
    for html_file in html_files:
        try:
            # Create corresponding JSON filename
            json_file = json_directory / f"{html_file.stem}.json"
            
            # Convert HTML to JSON
            profile = convert_html_to_profile_json(html_file, json_file)
            
            results.append({
                'html_file': str(html_file),
                'json_file': str(json_file),
                'success': True,
                'profile_name': profile.full_name,
                'company': profile.get_current_company(),
                'experience_count': len(profile.experience),
                'skills_count': len(profile.skills)
            })
            
        except Exception as e:
            results.append({
                'html_file': str(html_file),
                'json_file': None,
                'success': False,
                'error': str(e)
            })
    
    return results


def validate_linkedin_profile_json(json_path: Path) -> bool:
    """
    Validate that a JSON file contains valid LinkedInProfile data.
    
    Args:
        json_path: Path to JSON file to validate
        
    Returns:
        True if valid, False otherwise
    """
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Check required fields
        required_fields = ['full_name']
        if not all(field in data for field in required_fields):
            return False
        
        # Check data types
        if not isinstance(data.get('full_name'), str):
            return False
        
        if 'experience' in data and not isinstance(data['experience'], list):
            return False
        
        if 'education' in data and not isinstance(data['education'], list):
            return False
        
        if 'skills' in data and not isinstance(data['skills'], list):
            return False
        
        return True
        
    except Exception:
        return False
