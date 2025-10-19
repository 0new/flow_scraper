# Testing Guide - Scraper Quality Testing

This directory contains utilities and examples for testing individual scrapers and search strategies **without running the full orchestrator**.

## Why Test Individual Scrapers?

1. **Fast Iteration**: Test scrapers in seconds, not minutes
2. **Quality Assessment**: Evaluate scraping quality before deploying
3. **Strategy Comparison**: Compare different scrapers on the same data
4. **Debug Easily**: Isolate issues to specific scrapers
5. **No Database Required**: Test without orchestrator or database setup

## Quick Start

### 1. CLI Testing (Easiest)

Test any scraper from the command line:

```bash
# Test individual scraper
python main.py test-scraper github --name "Elon Musk" --company "Tesla"

# Test search functionality
python main.py test-search "John Doe Acme Corp email"

# Compare all scrapers
python main.py compare-scrapers --name "Jane Smith" --company "TechStart"
```

### 2. Using Test Utilities (Python)

```python
from tests.test_utils import TestPerson, run_scraper_test
from providers.scrapers.github import GitHubProvider

# Create test person
person = TestPerson.tech_founder()

# Test scraper
scraper = GitHubProvider()
result = run_scraper_test(scraper, person)

# Check results
print(f"Found {len(result.emails)} emails")
```

### 3. Running Example Tests

```bash
# Test GitHub scraper
python tests/examples/test_github_scraper.py

# Test custom scraper with mocks
python tests/examples/test_custom_scraper.py

# Compare scrapers
python tests/examples/test_scraper_comparison.py
```

## Test Utilities

### Person Factories

Quick ways to create test persons:

```python
from tests.test_utils import TestPerson

# Pre-built personas
tech_founder = TestPerson.tech_founder()
exec = TestPerson.enterprise_exec()
engineer = TestPerson.engineer()

# Custom person
person = TestPerson.create(
    name="John Doe",
    company="Acme Corp",
    title="Software Engineer"
)
```

### Mock Utilities

Test without real network calls:

```python
from tests.test_utils import MockSearchUtils, MockEngine

# Mock search results
mock_search = MockSearchUtils({
    "John Doe Acme email": ["https://acme.com/about"]
})

# Mock HTML responses
mock_engine = MockEngine({
    "https://acme.com/about": "<html>Contact: john@acme.com</html>"
})

# Use in tests
urls = await mock_search.multi_search("John Doe Acme email")
html = await mock_engine.fetch("https://acme.com/about")
```

### Test Runners

Quick test execution:

```python
from tests.test_utils import run_scraper_test, compare_scrapers

# Test single scraper
result = run_scraper_test(scraper, person)

# Compare multiple scrapers
results = compare_scrapers([
    GitHubProvider(),
    HarvesterProvider()
], person)
```

## CLI Commands Reference

### test-scraper

Test individual scraper quality:

```bash
python main.py test-scraper <scraper_name> [OPTIONS]

Options:
  --name TEXT       Person name (default: John Doe)
  --company TEXT    Company name (default: Acme Corp)
  --title TEXT      Job title (default: Software Engineer)
  --linkedin TEXT   LinkedIn URL (default: test URL)
  --location TEXT   Location

Examples:
  python main.py test-scraper github --name "Linus Torvalds" --company "Linux"
  python main.py test-scraper email_patterns --company "Microsoft"
  python main.py test-scraper harvester --name "Jane Smith"
```

Available scrapers:
- `github` - GitHub API + commit mining
- `harvester` - theHarvester OSINT aggregation
- `company_website` - Company website team pages
- `nitter` - Twitter/Nitter scraping
- `email_patterns` - Email pattern inference + SMTP
- Any custom scrapers in `providers/custom/`

### test-search

Test search functionality:

```bash
python main.py test-search "<query>" [OPTIONS]

Options:
  --engines TEXT      Comma-separated engines (default: google,bing)
  --max-results INT   Max results per engine (default: 10)

Examples:
  python main.py test-search "John Doe Acme Corp email"
  python main.py test-search "Elon Musk Tesla" --engines google
  python main.py test-search "Jane Smith" --max-results 20
```

### compare-scrapers

Compare all scrapers on same person:

```bash
python main.py compare-scrapers [OPTIONS]

Options:
  --name TEXT       Person name (default: John Doe)
  --company TEXT    Company name (default: Acme Corp)

Example:
  python main.py compare-scrapers --name "Bill Gates" --company "Microsoft"
```

## Component-Level Testing

Test search and extraction independently for rapid iteration:

### test-search-quality

Test just the search query generation and URL quality:

```bash
python main.py test-search-quality <scraper_name> [OPTIONS]

Options:
  --name TEXT       Person name (default: John Doe)
  --company TEXT    Company name (default: Acme Corp)
  --title TEXT      Job title (default: Software Engineer)

Examples:
  python main.py test-search-quality angellist --name "Elon Musk" --company "Tesla"
  python main.py test-search-quality my_scraper --name "Jane Smith" --company "TechStart"
```

Shows:
- Queries generated by the scraper
- URLs found from search
- Relevance scores for each URL
- Quality analysis (high/low quality URL counts)

**Use this to:**
- Verify search queries are specific enough
- Check if URLs look relevant before extracting
- Iterate on query generation without running full scraper

### test-extraction

Test just the extraction logic with a URL or HTML file:

```bash
python main.py test-extraction <scraper_name> [OPTIONS]

Options:
  --url TEXT         URL to fetch and extract from
  --html-file TEXT   HTML file to extract from
  --name TEXT        Person name (default: John Doe)
  --company TEXT     Company name (default: Acme Corp)
  --title TEXT       Job title (default: Software Engineer)

Examples:
  python main.py test-extraction angellist --url "https://angel.co/company/example"
  python main.py test-extraction my_scraper --html-file "test_page.html"
```

Shows:
- Emails extracted
- Twitter handles extracted
- Confidence scores
- Quality assessment

**Use this to:**
- Test extraction logic on known good pages
- Debug regex/parsing without running searches
- Save HTML samples for repeatable testing

### Component Testing Workflow

**Iterate 10x faster by testing components separately:**

```bash
# 1. Test search quality first
python main.py test-search-quality my_scraper --name "Real Person" --company "Real Co"

# Check: Are queries specific? Do URLs look relevant?

# 2. Fix queries in your scraper's generate_queries()

# 3. Test extraction on a good URL
python main.py test-extraction my_scraper --url "https://company.com/team"

# Check: Did it extract correctly? Is confidence scoring working?

# 4. Fix extraction in your scraper's extract()

# 5. Test full flow
python main.py test-scraper my_scraper --name "Real Person" --company "Real Co"
```

**Benefits:**
- Test one component at a time
- Fix search without running extraction
- Fix extraction without running search
- Save HTML files for repeatable tests
- Much faster iteration (seconds vs minutes)

## Example Workflows

### 1. Test New Scraper Strategy

```bash
# 1. Create your scraper in providers/custom/my_scraper.py
# 2. Test it immediately
python main.py test-scraper my_scraper --name "Real Person" --company "Real Company"

# 3. Compare with existing scrapers
python main.py compare-scrapers --name "Real Person" --company "Real Company"
```

### 2. Optimize Search Queries

```bash
# Test different query variations
python main.py test-search "John Doe Acme Corp email"
python main.py test-search "John Doe site:acme.com email"
python main.py test-search "Acme Corp John Doe contact"

# See which returns best URLs
```

### 3. Quality Assessment

```python
from tests.test_utils import TestPerson, compare_scrapers
from providers.scrapers.github import GitHubProvider
from providers.scrapers.harvester import HarvesterProvider

# Test on multiple personas
personas = [
    TestPerson.tech_founder(),
    TestPerson.enterprise_exec(),
    TestPerson.engineer()
]

scrapers = [GitHubProvider(), HarvesterProvider()]

for persona in personas:
    print(f"\nTesting: {persona.name}")
    results = compare_scrapers(scrapers, persona)
    # Analyze which scraper works best for each persona
```

### 4. Unit Testing with Mocks

```python
# See tests/examples/test_custom_scraper.py for full example

# Create mock data
mock_search = MockSearchUtils({
    "query": ["url1", "url2"]
})

mock_engine = MockEngine({
    "url1": "<html>email@example.com</html>"
})

# Replace scraper methods
scraper.search_all = lambda q: mock_search.multi_search(q)
scraper.crawl_all = lambda urls: mock_engine.fetch(urls[0])

# Test - no real network calls!
result = await scraper.scrape(person)

# Verify behavior
assert len(result.emails) > 0
```

## Example Test Scripts

### Basic Scraper Test

```python
# tests/examples/test_github_scraper.py
from tests.test_utils import TestPerson, run_scraper_test
from providers.scrapers.github import GitHubProvider

person = TestPerson.create(
    name="Linus Torvalds",
    company="Linux Foundation"
)

scraper = GitHubProvider()
result = run_scraper_test(scraper, person)

# Quality checks
if result.emails:
    avg_confidence = sum(e.confidence for e in result.emails) / len(result.emails)
    print(f"Average confidence: {avg_confidence:.1f}%")
```

### Mock-Based Test

```python
# tests/examples/test_custom_scraper.py
from tests.test_utils import TestPerson, MockSearchUtils, MockEngine

# Create mocks with controlled data
mock_search = MockSearchUtils({
    "John Doe email": ["https://example.com"]
})

mock_engine = MockEngine({
    "https://example.com": "Contact: john@example.com"
})

# Test scraper with mocks (no network calls)
# See full example in test_custom_scraper.py
```

### Comparison Test

```python
# tests/examples/test_scraper_comparison.py
from tests.test_utils import compare_scrapers, TestPerson

scrapers = [
    GitHubProvider(),
    HarvesterProvider(),
    EmailPatternsProvider()
]

person = TestPerson.tech_founder()
results = compare_scrapers(scrapers, person)

# Find best performer
# See full example in test_scraper_comparison.py
```

## Best Practices

1. **Start with CLI**: Use `python main.py test-scraper` for quick tests
2. **Use Mocks for Unit Tests**: Fast, reliable, no network dependencies
3. **Test with Real Data**: Validate with actual persons for quality assessment
4. **Compare Strategies**: Use `compare-scrapers` to find best performers
5. **Iterate Quickly**: Test individual scrapers instead of full pipeline
6. **Check Quality Metrics**: Look at confidence scores and success rates
7. **Test Edge Cases**: Minimal data, missing fields, unusual companies

## Quality Metrics to Track

When testing scrapers, monitor:

- **Success Rate**: % of times scraper finds data
- **Average Confidence**: Quality indicator (aim for >70%)
- **Execution Time**: Speed matters for 10K person processing
- **Email Verification**: SMTP verified emails are higher quality
- **Consistency**: Same results across multiple runs?
- **Coverage**: Works for different personas (tech, exec, etc)?

## Troubleshooting

### Scraper Not Found

```bash
❌ Scraper 'xyz' not found

# List available scrapers
python main.py test-scraper nonexistent
# Shows list of available scrapers
```

### No Results

```
⚠️  No data found
```

Possible reasons:
- Scraper requires API key (check .env)
- Person data insufficient (needs name/company)
- Network issues or rate limiting
- Scraper not suitable for this persona type

### Import Errors

```
ImportError: No module named 'xyz'
```

Install missing dependencies:
```bash
pip install -r requirements.txt
```

## Integration with Development Workflow

### Before Deployment

```bash
# 1. Test your scraper
python main.py test-scraper my_scraper --name "Test Person" --company "Test Co"

# 2. Compare with existing
python main.py compare-scrapers --name "Test Person" --company "Test Co"

# 3. If better, add to config/providers.yml
```

### During Development

```python
# Use mock-based tests for rapid iteration
# See tests/examples/test_custom_scraper.py

# 1. Write test with mocks
# 2. Implement scraper
# 3. Test with mocks (fast)
# 4. Test with real data (validation)
# 5. Deploy
```

### Production Validation

```bash
# Sample real persons from your data
# Test each scraper's quality

for scraper in github harvester email_patterns; do
    echo "Testing $scraper..."
    python main.py test-scraper $scraper --name "Real Person" --company "Real Co"
done
```

## Additional Resources

- `/tests/test_utils.py` - Test utility functions and mocks
- `/tests/examples/` - Example test scripts
- `/DEVELOPMENT.md` - Full development guide
- `/providers/scrapers/` - Reference scraper implementations

## Summary

**Old Way (Slow):**
```bash
# Import data → Setup DB → Run orchestrator → Export → Analyze
# 5-10 minutes per test
```

**New Way (Fast):**
```bash
# Test scraper directly
python main.py test-scraper github --name "Person" --company "Co"
# 10-30 seconds per test
```

This enables **10-100x faster iteration** for developing and optimizing scrapers.

