"""
Tests for LinkedIn HTML Scraper

Unit and integration tests for the LinkedIn HTML scraper functionality.
"""

import pytest
import asyncio
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import json

from core.models import (
    Person,
    EnrichmentResult,
    LinkedInProfile,
    Experience,
    Education,
    Skill,
)
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper
from utils.linkedin_html_utils import (
    validate_linkedin_html,
    extract_profile_name_from_html,
    extract_linkedin_url_from_html,
    clean_text,
    parse_date_range,
    parse_duration,
    extract_connections_count,
)


class TestLinkedInHTMLScraper:
    """Test cases for LinkedInHTMLScraper class."""

    @pytest.fixture
    def scraper(self):
        """Create a scraper instance for testing."""
        return LinkedInHTMLScraper()

    @pytest.fixture
    def sample_person(self):
        """Create a sample person for testing."""
        return Person(
            linkedin_url="https://linkedin.com/in/test",
            name="Test User",
            company="Test Company",
            title="Software Engineer",
        )

    @pytest.fixture
    def sample_html(self):
        """Sample LinkedIn HTML content for testing."""
        return """
        <html>
            <head>
                <title>Test User | LinkedIn</title>
                <meta property="og:url" content="https://www.linkedin.com/in/test-user">
            </head>
            <body>
                <main>
                    <h1 class="text-heading-xlarge">Test User</h1>
                    <div class="text-body-medium break-words">Software Engineer at Test Company</div>
                    <span class="text-body-small inline break-words">San Francisco, CA</span>
                    <ul class="pv-top-card--list-bullet">
                        <li><span>500+ connections</span></li>
                    </ul>
                    <div id="about">
                        <div class="pv-shared-text-with-see-more">
                            <span aria-hidden="true">Experienced software engineer with expertise in Python and web development.</span>
                        </div>
                    </div>
                    <div id="experience">
                        <div>
                            <ul>
                                <li class="artdeco-list__item">
                                    <div class="display-flex align-items-center mr1 t-bold">
                                        <span aria-hidden="true">Senior Software Engineer</span>
                                    </div>
                                    <span class="t-14 t-normal">
                                        <span aria-hidden="true">Test Company · Full-time</span>
                                    </span>
                                    <span class="t-14 t-normal t-black--light">
                                        <span aria-hidden="true">Jan 2020 - Present · 4 yrs</span>
                                    </span>
                                </li>
                            </ul>
                        </div>
                    </div>
                    <div id="education">
                        <div>
                            <ul class="pvs-list">
                                <li class="artdeco-list__item">
                                    <div class="display-flex align-items-center mr1">
                                        <span aria-hidden="true">University of California</span>
                                    </div>
                                    <span class="t-14 t-normal">
                                        <span aria-hidden="true">Bachelor of Science in Computer Science</span>
                                    </span>
                                    <span class="t-14 t-normal t-black--light">
                                        <span aria-hidden="true">2016 - 2020</span>
                                    </span>
                                </li>
                            </ul>
                        </div>
                    </div>
                    <div id="skills">
                        <div>
                            <ul class="pvs-list">
                                <li class="artdeco-list__item">
                                    <div class="display-flex align-items-center mr1 t-bold">
                                        <span aria-hidden="true">Python</span>
                                    </div>
                                    <div class="display-flex align-items-center t-14 t-normal t-black--light">
                                        <span aria-hidden="true">25 endorsements</span>
                                    </div>
                                </li>
                            </ul>
                        </div>
                    </div>
                    <section class="pv-contact-info__contact-type">
                        <h3>Email</h3>
                        <a href="mailto:test@example.com">test@example.com</a>
                    </section>
                    <a href="https://twitter.com/testuser">@testuser</a>
                    <a href="https://instagram.com/testuser">@testuser</a>
                </main>
            </body>
        </html>
        """

    def test_scraper_initialization(self, scraper):
        """Test scraper initialization."""
        assert scraper.name == "linkedin_html"
        assert (
            scraper.description
            == "LinkedIn profile scraper for SingleFile HTML exports"
        )
        assert scraper.type == "direct"
        assert scraper.default_mode == "detailed"

    def test_can_handle(self, scraper, sample_person):
        """Test can_handle method."""
        assert scraper.can_handle(sample_person) is True

    @pytest.mark.asyncio
    async def test_scrape_with_html_file(
        self, scraper, sample_person, sample_html, tmp_path
    ):
        """Test scraping with HTML file path in context."""
        # Create temporary HTML file
        html_file = tmp_path / "test_profile.html"
        html_file.write_text(sample_html)

        context = {"html_file": str(html_file), "mode": "detailed"}

        # Mock the crawl4ai calls to avoid actual web crawling
        with patch(
            "providers.scrapers.linkedin_html_scraper.AsyncWebCrawler"
        ) as mock_crawler:
            # Mock successful extraction
            mock_result = Mock()
            mock_result.success = True
            mock_result.extracted_content = json.dumps(
                [
                    {
                        "full_name": "Test User",
                        "headline": "Software Engineer at Test Company",
                        "location": "San Francisco, CA",
                        "connections_info": "500+ connections",
                        "summary": "Experienced software engineer with expertise in Python and web development.",
                        "experience": [
                            {
                                "title": "Senior Software Engineer",
                                "company_and_type_raw": "Test Company · Full-time",
                                "dates_and_duration_raw": "Jan 2020 - Present · 4 yrs",
                            }
                        ],
                        "education": [
                            {
                                "school": "University of California",
                                "degree_and_field_raw": "Bachelor of Science in Computer Science",
                                "dates": "2016 - 2020",
                            }
                        ],
                        "skills": [
                            {"name": "Python", "endorsements_count": "25 endorsements"}
                        ],
                        "contact_info_sections": [
                            {"type_header": "Email", "link": "mailto:test@example.com"}
                        ],
                    }
                ]
            )

            # Mock social media extraction
            mock_social_result = Mock()
            mock_social_result.success = True
            mock_social_result.extracted_content = json.dumps(
                [
                    {
                        "twitter_links": ["https://twitter.com/testuser"],
                        "instagram_links": ["https://instagram.com/testuser"],
                    }
                ]
            )

            # Mock email extraction
            mock_email_result = Mock()
            mock_email_result.success = True
            mock_email_result.extracted_content = json.dumps(
                [{"value": "test@example.com"}]
            )

            # Configure mock crawler
            mock_crawler_instance = AsyncMock()
            mock_crawler_instance.arun.side_effect = [
                mock_result,
                mock_email_result,
                mock_social_result,
            ]
            mock_crawler.return_value.__aenter__.return_value = mock_crawler_instance

            # Run scraper
            result = await scraper.scrape(sample_person, context)

            # Verify result
            assert isinstance(result, EnrichmentResult)
            assert result.source == "linkedin_html"
            assert result.error is None
            assert len(result.emails) > 0
            assert len(result.social_profiles) > 0
            assert result.raw_data is not None

    @pytest.mark.asyncio
    async def test_scrape_with_html_content(self, scraper, sample_person, sample_html):
        """Test scraping with direct HTML content in context."""
        context = {"html_content": sample_html, "mode": "basic"}

        # Mock the crawl4ai calls
        with patch(
            "providers.scrapers.linkedin_html_scraper.AsyncWebCrawler"
        ) as mock_crawler:
            # Mock successful extraction
            mock_result = Mock()
            mock_result.success = True
            mock_result.extracted_content = json.dumps(
                [
                    {
                        "full_name": "Test User",
                        "headline": "Software Engineer at Test Company",
                        "location": "San Francisco, CA",
                    }
                ]
            )

            # Mock social media extraction
            mock_social_result = Mock()
            mock_social_result.success = True
            mock_social_result.extracted_content = json.dumps(
                [{"twitter_links": [], "instagram_links": []}]
            )

            # Mock email extraction
            mock_email_result = Mock()
            mock_email_result.success = True
            mock_email_result.extracted_content = json.dumps([])

            # Configure mock crawler
            mock_crawler_instance = AsyncMock()
            mock_crawler_instance.arun.side_effect = [
                mock_result,
                mock_email_result,
                mock_social_result,
            ]
            mock_crawler.return_value.__aenter__.return_value = mock_crawler_instance

            # Run scraper
            result = await scraper.scrape(sample_person, context)

            # Verify result
            assert isinstance(result, EnrichmentResult)
            assert result.source == "linkedin_html"
            assert result.error is None

    @pytest.mark.asyncio
    async def test_scrape_no_html_content(self, scraper, sample_person):
        """Test scraping with no HTML content in context."""
        context = {}

        result = await scraper.scrape(sample_person, context)

        assert isinstance(result, EnrichmentResult)
        assert result.error == "No HTML content provided in context"
        assert len(result.emails) == 0
        assert len(result.social_profiles) == 0

    @pytest.mark.asyncio
    async def test_scrape_file_not_found(self, scraper, sample_person):
        """Test scraping with non-existent HTML file."""
        context = {"html_file": "/nonexistent/file.html", "mode": "detailed"}

        result = await scraper.scrape(sample_person, context)

        assert isinstance(result, EnrichmentResult)
        assert result.error is not None
        assert "File not found" in result.error

    def test_build_basic_schema(self, scraper):
        """Test basic schema building."""
        schema = scraper._build_basic_schema()

        assert schema["name"] == "LinkedInProfileBasic"
        assert schema["baseSelector"] == "body"
        assert schema["isSingle"] is True
        assert "fields" in schema
        assert len(schema["fields"]) > 0

    def test_build_detailed_schema(self, scraper):
        """Test detailed schema building."""
        schema = scraper._build_detailed_schema()

        assert schema["name"] == "LinkedInProfileComprehensive"
        assert schema["baseSelector"] == "body"
        assert schema["isSingle"] is True
        assert "fields" in schema
        assert len(schema["fields"]) > 0

    def test_post_process_data(self, scraper):
        """Test data post-processing."""
        raw_data = {
            "connections_info": "500+ connections",
            "experience": [
                {
                    "title": "Software Engineer",
                    "company_and_type_raw": "Test Company · Full-time",
                    "dates_and_duration_raw": "Jan 2020 - Present · 4 yrs",
                }
            ],
            "education": [
                {
                    "school": "University",
                    "degree_and_field_raw": "Computer Science",
                    "dates": "2016 - 2020",
                }
            ],
            "skills": [{"name": "Python", "endorsements_count": "25 endorsements"}],
            "contact_info_sections": [
                {"type_header": "Email", "link": "mailto:test@example.com"}
            ],
        }

        processed = scraper._post_process_data(raw_data)

        assert processed["connections_count"] == 500
        assert len(processed["experience"]) == 1
        assert processed["experience"][0]["company_name"] == "Test Company"
        assert processed["experience"][0]["employment_type"] == "Full-time"
        assert processed["contact_info"]["email"] == "test@example.com"

    def test_parse_date_range(self, scraper):
        """Test date range parsing."""
        # Test normal date range
        result = scraper._parse_date_range("Jan 2020 - Dec 2023")
        assert result["start_date"] == "Jan 2020"
        assert result["end_date"] == "Dec 2023"
        assert result["is_current"] is False

        # Test current position
        result = scraper._parse_date_range("Jan 2020 - Present")
        assert result["start_date"] == "Jan 2020"
        assert result["end_date"] is None
        assert result["is_current"] is True

        # Test empty string
        result = scraper._parse_date_range("")
        assert result["start_date"] is None
        assert result["end_date"] is None
        assert result["is_current"] is False

    def test_parse_duration(self, scraper):
        """Test duration parsing."""
        # Test years and months
        result = scraper._parse_duration("2 yrs 3 mos")
        assert result["years"] == 2
        assert result["months"] == 3

        # Test years only
        result = scraper._parse_duration("4 yrs")
        assert result["years"] == 4
        assert result["months"] is None

        # Test months only
        result = scraper._parse_duration("6 mos")
        assert result["years"] is None
        assert result["months"] == 6

        # Test empty string
        result = scraper._parse_duration("")
        assert result["years"] is None
        assert result["months"] is None

    def test_extract_connections_count(self, scraper):
        """Test connections count extraction."""
        assert scraper._extract_connections_count("500+ connections") == 500
        assert scraper._extract_connections_count("1000 connections") == 1000
        assert scraper._extract_connections_count("No connections") is None
        assert scraper._extract_connections_count("") is None

    def test_clean_text(self, scraper):
        """Test text cleaning."""
        assert scraper._clean_text("  Hello   World  ") == "Hello World"
        assert scraper._clean_text("") == ""
        assert scraper._clean_text(None) == ""

    def test_is_valid_email(self, scraper):
        """Test email validation."""
        assert scraper._is_valid_email("test@example.com") is True
        assert scraper._is_valid_email("user.name+tag@domain.co.uk") is True
        assert scraper._is_valid_email("invalid-email") is False
        assert scraper._is_valid_email("@domain.com") is False
        assert scraper._is_valid_email("") is False


class TestLinkedInHTMLUtils:
    """Test cases for LinkedIn HTML utilities."""

    def test_validate_linkedin_html(self):
        """Test LinkedIn HTML validation."""
        # Valid LinkedIn HTML
        valid_html = """
        <html>
            <body>
                <h1 class="text-heading-xlarge">John Doe</h1>
                <div class="pv-top-card">Profile</div>
                <div id="experience">Experience</div>
                <div id="education">Education</div>
                <div id="skills">Skills</div>
            </body>
        </html>
        """
        assert validate_linkedin_html(valid_html) is True

        # Invalid HTML (too short)
        assert validate_linkedin_html("short") is False

        # Invalid HTML (no LinkedIn indicators)
        invalid_html = "<html><body><h1>Not LinkedIn</h1></body></html>"
        assert validate_linkedin_html(invalid_html) is False

    def test_extract_profile_name_from_html(self):
        """Test profile name extraction."""
        html = '<h1 class="text-heading-xlarge">John Doe</h1>'
        assert extract_profile_name_from_html(html) == "John Doe"

        html = "<title>Jane Smith | LinkedIn</title>"
        assert extract_profile_name_from_html(html) == "Jane Smith"

        html = "<html><body>No name here</body></html>"
        assert extract_profile_name_from_html(html) is None

    def test_extract_linkedin_url_from_html(self):
        """Test LinkedIn URL extraction."""
        html = '<link rel="canonical" href="https://www.linkedin.com/in/johndoe">'
        assert (
            extract_linkedin_url_from_html(html)
            == "https://www.linkedin.com/in/johndoe"
        )

        html = (
            '<meta property="og:url" content="https://www.linkedin.com/in/janesmith">'
        )
        assert (
            extract_linkedin_url_from_html(html)
            == "https://www.linkedin.com/in/janesmith"
        )

        html = "<html><body>No URL here</body></html>"
        assert extract_linkedin_url_from_html(html) is None

    def test_clean_text(self):
        """Test text cleaning utility."""
        assert clean_text("  Hello   World  ") == "Hello World"
        assert clean_text("&amp; &lt; &gt;") == "& < >"
        assert clean_text("") == ""

    def test_parse_date_range(self):
        """Test date range parsing utility."""
        result = parse_date_range("Jan 2020 - Dec 2023")
        assert result["start_date"] == "Jan 2020"
        assert result["end_date"] == "Dec 2023"
        assert result["is_current"] is False

        result = parse_date_range("Jan 2020 - Present")
        assert result["start_date"] == "Jan 2020"
        assert result["end_date"] is None
        assert result["is_current"] is True

    def test_parse_duration(self):
        """Test duration parsing utility."""
        result = parse_duration("2 yrs 3 mos")
        assert result["years"] == 2
        assert result["months"] == 3

        result = parse_duration("4 yrs")
        assert result["years"] == 4
        assert result["months"] is None

    def test_extract_connections_count(self):
        """Test connections count extraction utility."""
        assert extract_connections_count("500+ connections") == 500
        assert extract_connections_count("1000 connections") == 1000
        assert extract_connections_count("No connections") is None


@pytest.mark.asyncio
async def test_integration_with_flow():
    """Integration test with Flow system."""
    from core.flow.flow import Flow
    from core.registry import registry

    # Register scraper
    scraper = LinkedInHTMLScraper()
    registry.register_scraper("linkedin_html", scraper)

    # Create flow
    flow = Flow(name="test_flow").scrape_with(["linkedin_html"])

    # Create person
    person = Person(linkedin_url="https://linkedin.com/in/test", name="Test User")

    # Mock HTML content
    html_content = """
    <html>
        <body>
            <h1 class="text-heading-xlarge">Test User</h1>
            <div class="text-body-medium">Software Engineer</div>
        </body>
    </html>
    """

    context = {"html_content": html_content, "mode": "basic"}

    # Mock crawl4ai
    with patch(
        "providers.scrapers.linkedin_html_scraper.AsyncWebCrawler"
    ) as mock_crawler:
        mock_result = Mock()
        mock_result.success = True
        mock_result.extracted_content = json.dumps(
            [{"full_name": "Test User", "headline": "Software Engineer"}]
        )

        mock_social_result = Mock()
        mock_social_result.success = True
        mock_social_result.extracted_content = json.dumps(
            [{"twitter_links": [], "instagram_links": []}]
        )

        mock_email_result = Mock()
        mock_email_result.success = True
        mock_email_result.extracted_content = json.dumps([])

        mock_crawler_instance = AsyncMock()
        mock_crawler_instance.arun.side_effect = [
            mock_result,
            mock_email_result,
            mock_social_result,
        ]
        mock_crawler.return_value.__aenter__.return_value = mock_crawler_instance

        # Execute flow
        result = await flow.execute(person)

        # Verify result
        assert isinstance(result, EnrichmentResult)
        assert result.source == "flow:test_flow"


class TestLinkedInProfileModels:
    """Test cases for LinkedIn profile data models."""

    def test_experience_model(self):
        """Test Experience dataclass."""
        exp = Experience(
            title="Software Engineer",
            company_name="Acme Corp",
            employment_type="Full-time",
            location="San Francisco, CA",
            start_date="Jan 2020",
            end_date="Present",
            is_current=True,
            duration_years=4,
            duration_months=6,
        )

        assert exp.title == "Software Engineer"
        assert exp.company_name == "Acme Corp"
        assert exp.is_current is True
        assert exp.duration_years == 4

    def test_education_model(self):
        """Test Education dataclass."""
        edu = Education(
            school="University of California",
            degree="Bachelor of Science",
            field_of_study="Computer Science",
            start_year=2016,
            end_year=2020,
        )

        assert edu.school == "University of California"
        assert edu.degree == "Bachelor of Science"
        assert edu.start_year == 2016
        assert edu.end_year == 2020

    def test_skill_model(self):
        """Test Skill dataclass."""
        skill = Skill(name="Python", endorsements_count=25)

        assert skill.name == "Python"
        assert skill.endorsements_count == 25

    def test_linkedin_profile_model(self):
        """Test LinkedInProfile dataclass."""
        # Create sample data
        experience = [
            Experience(
                title="Software Engineer", company_name="Acme Corp", is_current=True
            )
        ]

        education = [
            Education(school="University of California", degree="Bachelor of Science")
        ]

        skills = [
            Skill(name="Python", endorsements_count=25),
            Skill(name="JavaScript", endorsements_count=15),
        ]

        profile = LinkedInProfile(
            full_name="John Doe",
            headline="Software Engineer at Acme Corp",
            location="San Francisco, CA",
            experience=experience,
            education=education,
            skills=skills,
            emails=["john@acme.com"],
            twitter_handles=["johndoe"],
            linkedin_url="https://linkedin.com/in/johndoe",
        )

        # Test basic properties
        assert profile.full_name == "John Doe"
        assert profile.headline == "Software Engineer at Acme Corp"
        assert len(profile.experience) == 1
        assert len(profile.education) == 1
        assert len(profile.skills) == 2

        # Test helper methods
        assert profile.get_current_company() == "Acme Corp"
        assert profile.get_current_title() == "Software Engineer"

        # Test domain generation
        company_domains = profile.get_company_domains()
        assert "acme.com" in company_domains
        assert "acmecorp.com" in company_domains

        # Test technical skills
        technical_skills = profile.get_technical_skills()
        assert "Python" in technical_skills
        assert "JavaScript" in technical_skills

    def test_linkedin_profile_serialization(self):
        """Test LinkedInProfile JSON serialization."""
        profile = LinkedInProfile(
            full_name="Jane Smith",
            headline="Data Scientist",
            experience=[
                Experience(
                    title="Data Scientist", company_name="Tech Corp", is_current=True
                )
            ],
            skills=[
                Skill(name="Python", endorsements_count=30),
                Skill(name="Machine Learning", endorsements_count=20),
            ],
        )

        # Test to_dict
        data = profile.to_dict()
        assert data["full_name"] == "Jane Smith"
        assert data["headline"] == "Data Scientist"
        assert len(data["experience"]) == 1
        assert len(data["skills"]) == 2

        # Test from_dict
        profile2 = LinkedInProfile.from_dict(data)
        assert profile2.full_name == "Jane Smith"
        assert profile2.headline == "Data Scientist"
        assert len(profile2.experience) == 1
        assert len(profile2.skills) == 2
        assert profile2.get_current_company() == "Tech Corp"

    def test_linkedin_profile_domain_guessing(self):
        """Test domain guessing functionality."""
        profile = LinkedInProfile(
            full_name="Test User",
            experience=[
                Experience(title="Software Engineer", company_name="Acme Corporation", is_current=True),
                Experience(title="Senior Developer", company_name="Google Inc", is_current=False),
            ],
            education=[Education(school="Stanford University")],
        )

        # Test company domain guessing
        company_domains = profile.get_company_domains()
        assert "acme.com" in company_domains
        assert "acmecorp.com" in company_domains
        assert "google.com" in company_domains

        # Test education domain guessing
        education_domains = profile.get_education_domains()
        assert "stanford.edu" in education_domains

    def test_linkedin_profile_technical_skills(self):
        """Test technical skills detection."""
        profile = LinkedInProfile(
            full_name="Tech Person",
            skills=[
                Skill(name="Python", endorsements_count=25),
                Skill(name="JavaScript", endorsements_count=20),
                Skill(name="Project Management", endorsements_count=15),
                Skill(name="AWS", endorsements_count=30),
                Skill(name="Docker", endorsements_count=10),
            ],
        )

        technical_skills = profile.get_technical_skills()
        assert "Python" in technical_skills
        assert "JavaScript" in technical_skills
        assert "AWS" in technical_skills
        assert "Docker" in technical_skills
        assert "Project Management" not in technical_skills  # Not technical


class TestLinkedInProfileGenerator:
    """Test cases for LinkedInProfileGenerator."""

    @pytest.fixture
    def sample_profile(self):
        """Create a sample LinkedInProfile for testing."""
        return LinkedInProfile(
            full_name="John Doe",
            headline="Software Engineer at Acme Corp",
            location="San Francisco, CA",
            experience=[
                Experience(
                    title="Software Engineer", company_name="Acme Corp", is_current=True
                )
            ],
            education=[
                Education(school="Stanford University", degree="Bachelor of Science")
            ],
            skills=[
                Skill(name="Python", endorsements_count=25),
                Skill(name="JavaScript", endorsements_count=20),
            ],
            emails=["john@acme.com"],
            twitter_handles=["johndoe"],
        )

    @pytest.fixture
    def generator(self):
        """Create LinkedInProfileGenerator instance."""
        from core.generators.linkedin_profile_generator import LinkedInProfileGenerator

        return LinkedInProfileGenerator()

    @pytest.mark.asyncio
    async def test_generate_with_profile(self, generator, sample_profile):
        """Test generation with LinkedIn profile data."""
        person = Person(linkedin_url="https://linkedin.com/in/johndoe", name="John Doe")
        context = {"linkedin_profile": sample_profile}

        generated = await generator.generate(person, context)

        assert "email_patterns" in generated
        assert "search_queries" in generated
        assert "social_handles" in generated
        assert "company_domains" in generated
        assert "education_domains" in generated
        assert "technical_skills" in generated

        # Check email patterns
        email_patterns = generated["email_patterns"]
        assert len(email_patterns) > 0
        assert any("john.doe@acme.com" in p["pattern"] for p in email_patterns)

        # Check search queries
        search_queries = generated["search_queries"]
        assert len(search_queries) > 0
        assert any("Acme Corp" in q["query"] for q in search_queries)

        # Check social handles
        social_handles = generated["social_handles"]
        assert len(social_handles) > 0
        assert any(h["platform"] == "twitter" for h in social_handles)

    @pytest.mark.asyncio
    async def test_generate_without_profile(self, generator):
        """Test generation without LinkedIn profile data."""
        person = Person(linkedin_url="https://linkedin.com/in/test", name="Test User")
        context = {}

        generated = await generator.generate(person, context)

        # Should return empty dict when no profile data
        assert generated == {}

    def test_can_generate(self, generator):
        """Test can_generate method."""
        person = Person(linkedin_url="https://linkedin.com/in/test", name="Test User")

        # Should always return True (actual check happens in generate method)
        assert generator.can_generate(person) is True


class TestLinkedInProfilePipeline:
    """Test cases for LinkedIn profile pipeline integration."""

    @pytest.mark.asyncio
    async def test_html_scraper_with_context_storage(self):
        """Test that HTML scraper stores LinkedInProfile in context."""
        scraper = LinkedInHTMLScraper()
        person = Person(linkedin_url="https://linkedin.com/in/test", name="Test User")

        # Mock HTML content
        html_content = """
        <html>
            <body>
                <h1 class="text-heading-xlarge">John Doe</h1>
                <div class="text-body-medium">Software Engineer at Acme Corp</div>
            </body>
        </html>
        """

        context = {"html_content": html_content, "mode": "basic"}

        # Mock crawl4ai
        with patch(
            "providers.scrapers.linkedin_html_scraper.AsyncWebCrawler"
        ) as mock_crawler:
            mock_result = Mock()
            mock_result.success = True
            mock_result.extracted_content = json.dumps(
                [
                    {
                        "full_name": "John Doe",
                        "headline": "Software Engineer at Acme Corp",
                    }
                ]
            )

            mock_social_result = Mock()
            mock_social_result.success = True
            mock_social_result.extracted_content = json.dumps(
                [{"twitter_links": [], "instagram_links": []}]
            )

            mock_email_result = Mock()
            mock_email_result.success = True
            mock_email_result.extracted_content = json.dumps([])

            mock_crawler_instance = AsyncMock()
            mock_crawler_instance.arun.side_effect = [
                mock_result,
                mock_email_result,
                mock_social_result,
            ]
            mock_crawler.return_value.__aenter__.return_value = mock_crawler_instance

            # Run scraper
            result = await scraper.scrape(person, context)

            # Check that LinkedInProfile was stored in context
            assert "linkedin_profile" in context
            linkedin_profile = context["linkedin_profile"]
            assert isinstance(linkedin_profile, LinkedInProfile)
            assert linkedin_profile.full_name == "John Doe"
            assert linkedin_profile.headline == "Software Engineer at Acme Corp"

    @pytest.mark.asyncio
    async def test_flow_with_linkedin_profile_generator(self):
        """Test flow integration with LinkedInProfileGenerator."""
        from core.flow.flow import Flow
        from core.generators.linkedin_profile_generator import LinkedInProfileGenerator
        from core.registry import registry

        # Register generator
        registry.register_generator("linkedin_profile", LinkedInProfileGenerator())

        # Create flow
        flow = Flow(name="test_flow").generate_with(["linkedin_profile"])

        # Create person and context with LinkedInProfile
        person = Person(linkedin_url="https://linkedin.com/in/test", name="Test User")
        profile = LinkedInProfile(
            full_name="Test User",
            experience=[
                Experience(title="Engineer", company_name="Test Corp", is_current=True)
            ],
        )
        context = {"linkedin_profile": profile}

        # Execute flow
        result = await flow.execute(person)

        # Check that generation was successful
        assert result is not None
        # Note: The actual result depends on the flow implementation


if __name__ == "__main__":
    pytest.main([__file__])
