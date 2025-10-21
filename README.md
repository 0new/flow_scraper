# Flow Scraper

A powerful, modular data enrichment system built on a four-component architecture: **Generators**, **Searchers**, **Scrapers**, and **Validators**. This system can extract emails, social media profiles, and other contact information from LinkedIn profiles and web searches with high accuracy and confidence scoring.

## 🏗️ Architecture Overview

The Flow Scraper uses a clean, composable architecture with four main components:

```mermaid
graph TD
    A[Person Data] --> B[Generators]
    B --> C[Searchers]
    C --> D[Scrapers]
    D --> E[Validators]
    E --> F[Enriched Result]
    
    B1[Email Patterns] --> B
    B2[Social Handles] --> B
    B3[Search Queries] --> B
    
    C1[Google Search] --> C
    C2[Bing Search] --> C
    C3[SerpAPI] --> C
    
    D1[LinkedIn HTML] --> D
    D2[Apify LinkedIn] --> D
    D3[Apollo] --> D
    
    E1[Email Syntax] --> E
    E2[SMTP Validation] --> E
    E3[Deduplication] --> E
```

### Core Components

- **🔧 Generators**: Create candidate data (email patterns, social handles, search queries)
- **🔍 Searchers**: Find URLs and raw information from search engines
- **📊 Scrapers**: Extract structured data from web pages and profiles
- **✅ Validators**: Verify, filter, and enhance the extracted data

## 🚀 Quick Start

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd flow_scraper
```

2. **Set up virtual environment**
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
uv pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
# Create .env file
cp .env.example .env

# Edit .env with your API keys
GOOGLE_API_KEY=your_google_api_key
GOOGLE_CSE_ID=your_google_cse_id
SERPAPI_KEY=your_serpapi_key
BING_API_KEY=your_bing_api_key
```

### Basic Usage

```python
import asyncio
from core.models import Person
from core.flow.flow import Flow

async def main():
    # Create a person to enrich
    person = Person(
        name="John Doe",
        company="Acme Corp",
        title="Software Engineer",
        linkedin_url="https://linkedin.com/in/johndoe"
    )
    
    # Create and configure a flow
    flow = (Flow("basic_enrichment")
        .search_with("google", query_template="{name} {company} email")
        .scrape_with(["linkedin_html"])
        .validate_with(["email_syntax", "deduplicator"])
    )
    
    # Execute the flow
    result = await flow.execute(person)
    
    print(f"Found {len(result.emails)} emails")
    print(f"Found {len(result.social_profiles)} social profiles")
    print(f"Confidence: {result.confidence:.1f}%")

if __name__ == "__main__":
    asyncio.run(main())
```

## 🔄 Flow System

The Flow system orchestrates the four components in a pipeline. You can chain operations together for complex data enrichment workflows.

### Flow Builder API

```python
from core.flow.flow import Flow

# Create a flow with chaining
flow = (Flow("my_flow", confidence_threshold=75.0)
    .generate_with(["email_patterns", "social_handles"])
    .search_with("multi", query_template="{name} {company} contact")
    .scrape_with(["linkedin_html", "apollo"])
    .validate_with(["email_syntax", "smtp_validator", "deduplicator"])
)
```

### Flow Configuration Options

- **`name`**: Flow identifier for debugging
- **`confidence_threshold`**: Stop execution when confidence reaches this level
- **`initial_context`**: Additional context data for the flow

### Advanced Flow Example

```python
async def advanced_linkedin_flow():
    person = Person(
        name="Jane Smith",
        company="TechCorp",
        title="Product Manager",
        location="San Francisco, CA"
    )
    
    # Multi-step flow with different search strategies
    flow = (Flow("comprehensive_enrichment", confidence_threshold=80.0)
        # Generate search queries and email patterns
        .generate_with(["email_patterns", "search_queries", "social_handles"])
        
        # Search with multiple engines
        .search_with("google", query_template="{name} {company} email", max_results=10)
        .search_with("bing", query_template="{name} {title} contact", max_results=5)
        
        # Scrape with multiple scrapers
        .scrape_with(["linkedin_html", "apollo"], max_urls=15)
        
        # Validate and filter results
        .validate_with(["email_syntax", "smtp_validator", "deduplicator"], min_confidence=0.6)
    )
    
    result = await flow.execute(person)
    return result
```

## 🔧 Individual Components

### Generators

Generators create candidate data from person information. They're standalone tools that can be used independently.

#### Available Generators

- **EmailPatternsGenerator**: Creates email pattern candidates
- **SocialHandlesGenerator**: Generates social media handle candidates  
- **SearchQueriesGenerator**: Creates search query variations

#### Using Generators Directly

```python
from core.generators.email_patterns import EmailPatternsGenerator
from core.models import Person

async def use_generator():
    person = Person(name="John Doe", company="Acme Corp")
    generator = EmailPatternsGenerator()
    
    result = await generator.generate(person)
    
    # Access generated email patterns
    email_patterns = result.raw_data.get('email_patterns', [])
    for pattern in email_patterns:
        print(f"Email: {pattern['email']} (confidence: {pattern['confidence']:.1f}%)")
```

#### Email Patterns Generator

```python
from core.generators.email_patterns import EmailPatternsGenerator

generator = EmailPatternsGenerator()
result = await generator.generate(person)

# Generated patterns include:
# - firstname.lastname@company.com
# - firstname@company.com  
# - flastname@company.com
# - And more variations with confidence scores
```

#### Social Handles Generator

```python
from core.generators.social_handles import SocialHandlesGenerator

generator = SocialHandlesGenerator()
result = await generator.generate(person)

# Generated handles for platforms like:
# - X (Twitter): @johndoe, @jdoe, @john_doe
# - Instagram: @johndoe, @jdoe
# - GitHub: johndoe, jdoe
```

### Searchers

Searchers find URLs and information from search engines. They can be used independently or combined.

#### Available Searchers

- **GoogleSearcher**: Google Custom Search API + scraping fallback
- **BingSearcher**: Bing search via web scraping
- **SerpAPISearcher**: SerpAPI service integration
- **MultiSearcher**: Combines multiple search engines

#### Using Searchers Directly

```python
from core.flow.searchers import GoogleSearcher, MultiSearcher

async def search_example():
    # Single search engine
    google = GoogleSearcher()
    result = await google.search("John Doe Acme Corp email", max_results=10)
    
    print(f"Found {len(result.raw_data['search_results'])} URLs")
    
    # Multi-engine search
    multi = MultiSearcher(engines=["google", "bing"])
    result = await multi.search("John Doe contact", max_results=15)
    
    print(f"Found {len(result.raw_data['search_results'])} unique URLs")
```

#### Google Search with API

```python
from core.flow.searchers import GoogleSearcher

# Configure with API credentials
searcher = GoogleSearcher(
    api_key="your_google_api_key",
    cse_id="your_custom_search_engine_id"
)

if searcher.is_available():
    result = await searcher.search("John Doe software engineer", max_results=10)
    urls = result.raw_data['search_results']
    snippets = result.raw_data.get('search_results_with_snippets', [])
```

### Scrapers

Scrapers extract structured data from web pages and profiles.

#### Available Scrapers

- **LinkedInHTMLScraper**: Extracts data from LinkedIn HTML files
- **ApifyLinkedInScraper**: Uses Apify for LinkedIn scraping
- **ApolloScraper**: Apollo.io integration

#### Using Scrapers Directly

```python
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper
from core.models import Person

async def scrape_example():
    person = Person(name="John Doe", company="Acme Corp")
    scraper = LinkedInHTMLScraper()
    
    # Provide HTML file path in context
    context = {"html_file": "/path/to/linkedin_profile.html"}
    result = await scraper.scrape(person, context)
    
    print(f"Found {len(result.emails)} emails")
    print(f"Found {len(result.social_profiles)} social profiles")
    print(f"Confidence: {result.confidence:.1f}%")
```

#### LinkedIn HTML Scraper

```python
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper

scraper = LinkedInHTMLScraper()

# Scrape from HTML file
context = {"html_file": "profile.html"}
result = await scraper.scrape(person, context)

# Access extracted data
if result.raw_data:
    profile_data = result.raw_data
    print(f"Name: {profile_data.get('full_name')}")
    print(f"Headline: {profile_data.get('headline')}")
    print(f"Location: {profile_data.get('location')}")
    print(f"Experience: {len(profile_data.get('experience', []))} positions")
    print(f"Education: {len(profile_data.get('education', []))} entries")
    print(f"Skills: {len(profile_data.get('skills', []))} skills")
```

### Validators

Validators verify, filter, and enhance extracted data.

#### Available Validators

- **EmailSyntaxValidator**: Validates email format
- **SMTPValidator**: Verifies email deliverability via SMTP
- **DeduplicatorValidator**: Removes duplicate entries
- **ConfidenceThresholdValidator**: Filters by confidence score
- **SocialProfileValidator**: Validates social media profiles

#### Using Validators Directly

```python
from core.validators.email_syntax import EmailSyntaxValidator
from core.validators.deduplicator import DeduplicatorValidator
from core.models import EnrichmentResult, EmailResult

async def validate_example():
    # Create sample result with emails
    result = EnrichmentResult(
        emails=[
            EmailResult("john@acme.com", "scraper", 85.0),
            EmailResult("invalid-email", "scraper", 50.0),
            EmailResult("john@acme.com", "scraper", 80.0),  # Duplicate
        ]
    )
    
    # Apply validators
    syntax_validator = EmailSyntaxValidator()
    dedup_validator = DeduplicatorValidator()
    
    result = await syntax_validator.validate(result)
    result = await dedup_validator.validate(result)
    
    print(f"Valid emails: {len(result.emails)}")
```

#### Email Validation Pipeline

```python
from core.validators.email_syntax import EmailSyntaxValidator
from core.validators.smtp_validator import SMTPValidator
from core.validators.deduplicator import DeduplicatorValidator

async def email_validation_pipeline(result):
    # Step 1: Check email syntax
    syntax_validator = EmailSyntaxValidator()
    result = await syntax_validator.validate(result)
    
    # Step 2: Check SMTP deliverability
    smtp_validator = SMTPValidator()
    result = await smtp_validator.validate(result)
    
    # Step 3: Remove duplicates
    dedup_validator = DeduplicatorValidator()
    result = await dedup_validator.validate(result)
    
    return result
```

## 📊 Data Models

### Person Model

```python
from core.models import Person

person = Person(
    linkedin_url="https://linkedin.com/in/johndoe",
    name="John Doe",
    company="Acme Corp",
    title="Software Engineer",
    location="San Francisco, CA",
    emails=["john@acme.com"],  # Will be populated by scrapers
    social_profiles=[          # Will be populated by scrapers
        {"platform": "x", "handle": "johndoe", "url": "https://x.com/johndoe"}
    ],
    websites=["https://acme.com"]  # Will be populated by scrapers
)
```

### EnrichmentResult Model

```python
from core.models import EnrichmentResult, EmailResult, SocialProfileResult

result = EnrichmentResult(
    source="flow:my_flow",
    emails=[
        EmailResult("john@acme.com", "linkedin_scraper", 85.0)
    ],
    social_profiles=[
        SocialProfileResult("x", "johndoe", "linkedin_scraper", 90.0)
    ],
    websites=["https://acme.com"],
    confidence=87.5,
    execution_time=2.3,
    raw_data={
        "search_results": ["https://linkedin.com/in/johndoe"],
        "profile_data": {...}
    }
)
```

## 🔧 Configuration

### Environment Variables

```bash
# Google Custom Search
GOOGLE_API_KEY=your_google_api_key
GOOGLE_CSE_ID=your_custom_search_engine_id

# SerpAPI
SERPAPI_KEY=your_serpapi_key

# Bing Search
BING_API_KEY=your_bing_api_key

# Apify (for LinkedIn scraping)
APIFY_API_TOKEN=your_apify_token

# Apollo.io
APOLLO_API_KEY=your_apollo_api_key
```

### Registry Configuration

```python
from core.registry import registry
from core.generators.email_patterns import EmailPatternsGenerator
from core.validators.email_syntax import EmailSyntaxValidator

# Register components
registry.register_generator("email_patterns", EmailPatternsGenerator())
registry.register_validator("email_syntax", EmailSyntaxValidator())

# List registered components
print("Generators:", registry.list_generators())
print("Validators:", registry.list_validators())
print("Scrapers:", registry.list_scrapers())
```

## 🧪 Examples

### Complete LinkedIn Enrichment Flow

```python
import asyncio
from core.models import Person
from core.flow.flow import Flow
from core.registry import registry
from scrapers.linkedin_html_scraper import LinkedInHTMLScraper

async def linkedin_enrichment_example():
    # Register components
    registry.register_scraper("linkedin_html", LinkedInHTMLScraper())
    
    # Create person
    person = Person(
        name="Jane Smith",
        company="TechCorp",
        title="Product Manager"
    )
    
    # Create flow
    flow = (Flow("linkedin_enrichment")
        .search_with("google", query_template="{name} {company} linkedin")
        .scrape_with(["linkedin_html"])
        .validate_with(["email_syntax", "deduplicator"])
    )
    
    # Execute with HTML file context
    context = {"html_file": "/path/to/linkedin_profile.html"}
    flow = Flow("linkedin_enrichment", initial_context=context)
    flow.scrape_with(["linkedin_html"])
    flow.validate_with(["email_syntax", "deduplicator"])
    
    result = await flow.execute(person)
    
    print(f"Enrichment Results:")
    print(f"  Emails: {len(result.emails)}")
    print(f"  Social Profiles: {len(result.social_profiles)}")
    print(f"  Confidence: {result.confidence:.1f}%")
    
    return result

if __name__ == "__main__":
    asyncio.run(linkedin_enrichment_example())
```

### Social Media Profile Discovery

```python
from core.flow.searchers import GoogleSearcher
from core.validators.social_profile_validator import RegexSocialValidator

async def find_social_profiles():
    person = Person(name="John Doe", company="Acme Corp")
    
    # Search for social profiles
    searcher = GoogleSearcher()
    search_result = await searcher.search(f"{person.name} {person.company} x OR twitter OR instagram OR github")
    
    urls = search_result.raw_data.get("search_results", [])
    
    # Filter and validate social media URLs
    social_platforms = ["twitter.com", "x.com", "instagram.com", "github.com"]
    social_urls = [url for url in urls if any(platform in url.lower() for platform in social_platforms)]
    
    # Validate profiles
    validator = RegexSocialValidator()
    validated_profiles = []
    
    for url in social_urls:
        validation_result = validator.validate(url)
        if validation_result.is_valid:
            validated_profiles.append({
                "platform": validation_result.platform,
                "handle": validation_result.handle,
                "url": url,
                "confidence": validation_result.confidence
            })
    
    return validated_profiles
```

### Batch Processing

```python
from core.batch_processor import BatchProcessor

async def batch_enrichment():
    # Create batch processor
    processor = BatchProcessor()
    
    # Define people to enrich
    people = [
        Person(name="John Doe", company="Acme Corp"),
        Person(name="Jane Smith", company="TechCorp"),
        Person(name="Bob Johnson", company="StartupXYZ")
    ]
    
    # Process in batches
    results = await processor.process_batch(
        people,
        flow_config={
            "search_with": ("google", "{name} {company} email"),
            "scrape_with": ["linkedin_html"],
            "validate_with": ["email_syntax", "deduplicator"]
        },
        batch_size=2
    )
    
    for person, result in results:
        print(f"{person.name}: {len(result.emails)} emails found")
```

## 🚀 Advanced Usage

### Custom Components

#### Creating a Custom Generator

```python
from core.generators.base import BaseGenerator
from core.models import Person

class CustomEmailGenerator(BaseGenerator):
    name = "custom_email"
    description = "Custom email pattern generator"
    
    async def _generate(self, person: Person) -> Dict[str, Any]:
        # Your custom logic here
        patterns = [
            f"{person.name.lower().replace(' ', '.')}@{person.company.lower()}.com",
            f"{person.name.split()[0][0]}{person.name.split()[-1]}@{person.company.lower()}.com"
        ]
        
        return {
            "custom_email_patterns": [
                {"email": pattern, "confidence": 75.0, "source": "custom"}
                for pattern in patterns
            ]
        }
```

#### Creating a Custom Validator

```python
from core.validators.base import BaseValidator
from core.models import EnrichmentResult

class CustomEmailValidator(BaseValidator):
    name = "custom_email_validator"
    description = "Custom email validation logic"
    
    async def _validate(self, result: EnrichmentResult) -> EnrichmentResult:
        # Your custom validation logic here
        valid_emails = []
        for email in result.emails:
            if "@company.com" in email.email:  # Custom business rule
                valid_emails.append(email)
        
        result.emails = valid_emails
        return result
```

### Performance Optimization

```python
# Use confidence thresholds for early termination
flow = Flow("optimized_flow", confidence_threshold=85.0)

# Limit search results to reduce processing time
flow.search_with("google", max_results=5)

# Use multiple scrapers in parallel
flow.scrape_with(["linkedin_html", "apollo"], max_urls=10)

# Apply strict validation to reduce noise
flow.validate_with(["email_syntax", "smtp_validator"], min_confidence=0.7)
```

## 🐛 Troubleshooting

### Common Issues

1. **API Key Not Found**
   ```python
   searcher = GoogleSearcher()
   if not searcher.is_available():
       print("Google API key not configured")
   ```

2. **HTML File Not Found**
   ```python
   from pathlib import Path
   
   html_file = "/path/to/profile.html"
   if not Path(html_file).exists():
       print(f"HTML file not found: {html_file}")
   ```

3. **Low Confidence Results**
   ```python
   # Increase confidence threshold
   flow = Flow("high_confidence", confidence_threshold=90.0)
   
   # Use more validators
   flow.validate_with(["email_syntax", "smtp_validator", "deduplicator"])
   ```

### Debugging

```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Check flow configuration
flow = Flow("debug_flow")
print(flow.describe())

# Check component availability
for component in registry.list_generators():
    print(f"Generator {component}: Available")
```

## 📈 Performance Tips

1. **Use confidence thresholds** to stop early when good results are found
2. **Limit search results** to reduce processing time
3. **Use multiple search engines** for better coverage
4. **Apply validators strategically** to filter noise
5. **Process in batches** for large datasets

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add your component following the base class patterns
4. Add tests and documentation
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with modern Python async/await patterns
- Uses httpx for HTTP requests
- Integrates with popular APIs (Google, SerpAPI, Apify)
- Designed for high performance and reliability


