"""
Flow orchestration system for the new four-component architecture.

Provides composable API for defining generate → search → scrape → validate chains.
Flow is the first-class coordinator that orchestrates Generator, Searcher, Scraper, and Validator components.
"""

import logging
from typing import List, Optional, Union, Dict, Any
from dataclasses import dataclass, field

from ..models import Person, EnrichmentResult
from ..registry import registry
from .searchers import BaseSearcher, GoogleSearcher, BingSearcher, SerpAPISearcher, MultiSearcher

logger = logging.getLogger(__name__)


@dataclass
class FlowStep:
    """Represents a single step in the flow"""
    step_type: str  # "generate", "search", "scrape", "validate"
    config: Dict[str, Any] = field(default_factory=dict)


class Flow:
    """
    Flow builder for composable generate → search → scrape → validate chains.
    
    Flow is the first-class coordinator that orchestrates the four components:
    - Generator: Creates candidate data
    - Searcher: Finds URLs and raw information
    - Scraper: Extracts structured data
    - Validator: Verifies or modifies results
    
    Usage:
        flow = (Flow()
            .generate_with(["email_patterns", "social_handles"])
            .search_with("google", query="{name} {company} email")
            .scrape_with(["company_website", "github"])
            .validate_with(["smtp_validator", "deduplicator"]))
        
        result = await flow.execute(person)
    """
    
    def __init__(self, name: str = "default", confidence_threshold: float = 50.0, initial_context: Dict[str, Any] = None):
        """
        Initialize flow builder.
        
        Args:
            name: Flow name for identification/debugging
            confidence_threshold: Confidence threshold for short-circuiting
            initial_context: Initial context to start with
        """
        self.name = name
        self.confidence_threshold = confidence_threshold
        self.steps: List[FlowStep] = []
        self._initial_context = initial_context or {}
        
        # Component references
        self._generators: List[str] = []
        self._searchers: List[BaseSearcher] = []
        self._scrapers: List[str] = []
        self._validators: List[str] = []
        
        # Configuration for multiple searches
        self._query_templates: List[str] = []
        self._max_results_list: List[int] = []
        self._max_urls_to_crawl: int = 10
        self._min_confidence: float = 0.5
    
    def generate_with(self, generators: List[str]) -> "Flow":
        """
        Add generation step to flow.
        
        Args:
            generators: List of generator names to use
            
        Returns:
            Self for chaining
        """
        self._generators = generators
        
        self.steps.append(FlowStep(
            step_type="generate",
            config={
                "generators": generators
            }
        ))
        
        return self
    
    def search_with(
        self,
        searcher: Union[str, BaseSearcher],
        query_template: str = None,
        max_results: int = 10
    ) -> "Flow":
        """
        Add search step to flow.
        
        Args:
            searcher: Search engine name ("google", "bing", "serpapi", "multi") or BaseSearcher instance
            query_template: Query template with placeholders like "{name}" and "{company}"
            max_results: Maximum results per search
            
        Returns:
            Self for chaining
        """
        # Create searcher instance if string name provided
        searcher_instance = None
        if isinstance(searcher, str):
            if searcher == "google":
                searcher_instance = GoogleSearcher()
            elif searcher == "bing":
                searcher_instance = BingSearcher()
            elif searcher == "serpapi":
                searcher_instance = SerpAPISearcher()
            elif searcher == "multi":
                searcher_instance = MultiSearcher()
            else:
                raise ValueError(f"Unknown searcher: {searcher}")
        else:
            searcher_instance = searcher
        
        # Append to lists for chaining
        self._searchers.append(searcher_instance)
        self._query_templates.append(query_template)
        self._max_results_list.append(max_results)
        
        self.steps.append(FlowStep(
            step_type="search",
            config={
                "searcher": searcher if isinstance(searcher, str) else searcher.name,
                "query_template": query_template,
                "max_results": max_results
            }
        ))
        
        return self
    
    def scrape_with(
        self,
        scrapers: List[Union[str, Any]],
        max_urls: int = 10
    ) -> "Flow":
        """
        Add scrape step to flow.
        
        Args:
            scrapers: List of scraper names or scraper instances
            max_urls: Maximum URLs to crawl
            
        Returns:
            Self for chaining
        """
        self._scrapers = scrapers
        self._max_urls_to_crawl = max_urls
        
        self.steps.append(FlowStep(
            step_type="scrape",
            config={
                "scrapers": [s if isinstance(s, str) else s.name for s in scrapers],
                "max_urls": max_urls
            }
        ))
        
        return self
    
    def validate_with(
        self,
        validators: List[str] = None,
        min_confidence: float = 0.5
    ) -> "Flow":
        """
        Add validation step to flow.
        
        Args:
            validators: List of validator names to apply
            min_confidence: Minimum confidence threshold (0.0-1.0)
            
        Returns:
            Self for chaining
        """
        self._validators = validators or []
        self._min_confidence = min_confidence
        
        self.steps.append(FlowStep(
            step_type="validate",
            config={
                "validators": validators or [],
                "min_confidence": min_confidence
            }
        ))
        
        return self
    
    async def execute(self, person: Person) -> EnrichmentResult:
        """
        Execute the flow for a person using the four-component architecture.
        
        Args:
            person: Person to enrich
            
        Returns:
            EnrichmentResult from flow execution
        """
        logger.debug(f"Executing flow '{self.name}' for {person.name}")
        
        result = EnrichmentResult(source=f"flow:{self.name}")
        result.raw_data['person'] = person  # Always include person data
        result.raw_data.update(self._initial_context)  # Include initial context
        
        try:
            # Step 1: Generate (if generators configured)
            if self._generators:
                result = await self._execute_generate(person, result)
                logger.debug(f"Flow '{self.name}' generated candidates: {list(result.raw_data.keys())}")
            
            # Step 2: Search (if searchers configured)
            if self._searchers:
                result = await self._execute_search(person, result)
                logger.debug(f"Flow '{self.name}' found {len(result.raw_data.get('search_results', []))} URLs from search")
            
            # Step 3: Scrape (if scrapers configured)
            if self._scrapers:
                result = await self._execute_scrape(person, result)
                logger.debug(
                    f"Flow '{self.name}' scraped: "
                    f"{len(result.emails)} emails, {len(result.social_profiles)} social profiles"
                )
                
                # Enrich the person object with scraped data
                self._enrich_person_from_result(person, result)
                
                # Check confidence threshold for short-circuiting
                if result.confidence >= self.confidence_threshold:
                    logger.debug(f"Flow '{self.name}' reached confidence threshold: {result.confidence}")
                    return result
            
            # Step 4: Validate (if validators configured)
            if self._validators or self._min_confidence > 0:
                result = await self._execute_validate(result)
                # Re-enrich person after validation in case validators modified data
                self._enrich_person_from_result(person, result)
            
            return result
        
        except Exception as e:
            logger.error(f"Error executing flow '{self.name}': {e}")
            result.error = str(e)
            return result
    
    async def _execute_generate(self, person: Person, result: EnrichmentResult) -> EnrichmentResult:
        """Execute generation step"""
        for generator_name in self._generators:
            generator = registry.get_generator(generator_name)
            if not generator:
                logger.warning(f"Generator '{generator_name}' not found in registry")
                continue
            
            if not generator.can_generate(person):
                logger.debug(f"Generator '{generator_name}' cannot generate for {person.name}")
                continue
            
            try:
                result = await generator.generate(person, result)
                logger.debug(f"Generator '{generator_name}' generated: {list(result.raw_data.keys())}")
            except Exception as e:
                logger.error(f"Error in generator '{generator_name}': {e}")
        
        return result
    
    async def _execute_search(self, person: Person, result: EnrichmentResult) -> EnrichmentResult:
        """Execute search step for all configured searchers"""
        if not self._searchers:
            logger.warning(f"No searchers configured for flow '{self.name}'")
            return result
        
        # Initialize search results storage
        all_urls = []
        all_snippets = []
        
        # Execute each search step
        for i, (searcher, query_template, max_results) in enumerate(zip(self._searchers, self._query_templates, self._max_results_list)):
            logger.debug(f"Executing search {i+1}/{len(self._searchers)} with {searcher.name}")
            
            # Build query from template
            query = self._build_query_from_template(person, query_template, result.raw_data)
            if not query:
                logger.warning(f"Could not build query for search {i+1} in flow '{self.name}'")
                continue
            
            # Execute search
            try:
                search_result = await searcher.search(query, max_results, result)
                
                # Accumulate URLs
                urls = search_result.raw_data.get('search_results', [])
                all_urls.extend(urls)
                
                # Accumulate snippets if available
                snippets = search_result.raw_data.get('search_results_with_snippets', [])
                all_snippets.extend(snippets)
                
                logger.debug(f"Search {i+1} found {len(urls)} URLs and {len(snippets)} snippets")
                
            except Exception as e:
                logger.error(f"Error in search {i+1} ({searcher.name}): {e}")
        
        # Deduplicate URLs while preserving order
        seen_urls = set()
        deduped_urls = []
        for url in all_urls:
            url_lower = url.lower()
            if url_lower not in seen_urls:
                seen_urls.add(url_lower)
                deduped_urls.append(url)
        
        # Store accumulated results
        result.raw_data['search_results'] = deduped_urls
        result.raw_data['urls'] = deduped_urls  # Keep for backward compatibility
        result.raw_data['search_results_with_snippets'] = all_snippets
        
        logger.debug(f"Total accumulated: {len(deduped_urls)} unique URLs, {len(all_snippets)} snippets")
        return result
    
    async def _execute_scrape(self, person: Person, result: EnrichmentResult) -> EnrichmentResult:
        """Execute scrape step using scrapers"""
        # Run each scraper
        for scraper_name in self._scrapers:
            scraper = registry.get_scraper(scraper_name)
            if not scraper:
                logger.warning(f"Scraper '{scraper_name}' not found in registry")
                continue
            
            if not scraper.can_handle(person):
                logger.debug(f"Scraper '{scraper_name}' cannot handle {person.name}")
                continue
            
            try:
                # Run scraper with result
                result = await scraper.scrape(person, result)
                logger.debug(f"Scraper '{scraper_name}' found: {len(result.emails)} emails, {len(result.social_profiles)} social profiles")
                
            except Exception as e:
                logger.error(f"Error in scraper '{scraper_name}': {e}")
        
        return result
    
    
    async def _execute_validate(self, result: EnrichmentResult) -> EnrichmentResult:
        """Execute validation step"""
        # Apply validators
        for validator_name in self._validators:
            validator = registry.get_validator(validator_name)
            if not validator:
                logger.warning(f"Validator '{validator_name}' not found in registry")
                continue
            
            if not validator.can_validate(result):
                logger.debug(f"Validator '{validator_name}' cannot validate this result")
                continue
            
            try:
                result = await validator.validate(result)
                logger.debug(f"Applied validator '{validator_name}'")
            except Exception as e:
                logger.error(f"Error in validator '{validator_name}': {e}")
        
        # Apply minimum confidence filter
        if self._min_confidence > 0:
            result.emails = [
                e for e in result.emails
                if e.confidence >= self._min_confidence * 100
            ]
            result.social_profiles = [
                s for s in result.social_profiles
                if s.confidence >= self._min_confidence * 100
            ]
        
        return result
    
    def _enrich_person_from_result(self, person: Person, result: EnrichmentResult) -> None:
        """
        Enrich the person object with data from the enrichment result.
        
        Args:
            person: Person object to enrich
            result: EnrichmentResult containing scraped data
        """
        # Update person with scraped emails
        if result.emails:
            person.emails = [email.email for email in result.emails]
        
        # Update person with scraped social profiles
        if result.social_profiles:
            person.social_profiles = [
                {
                    "platform": profile.platform,
                    "handle": profile.handle,
                    "url": profile.url
                }
                for profile in result.social_profiles
            ]
        
        # Update person with scraped websites
        if result.websites:
            person.websites = result.websites
        
        # Update person with basic profile data from raw_data if available
        if result.raw_data:
            raw_data = result.raw_data
            
            # Update name if found (always override with scraped data)
            if raw_data.get('full_name'):
                person.name = raw_data['full_name']
            
            # Update LinkedIn URL if found (always override with scraped data)
            if raw_data.get('contact_info', {}).get('linkedin_url'):
                person.linkedin_url = raw_data['contact_info']['linkedin_url']
            
            # Update company and title from current experience if found
            if raw_data.get('experience') and len(raw_data['experience']) > 0:
                current_exp = raw_data['experience'][0]  # First experience is usually current
                
                # Update company if found (always override with scraped data)
                if current_exp.get('company_name'):
                    person.company = current_exp['company_name']
                
                # Update title if found (always override with scraped data)
                if current_exp.get('title'):
                    person.title = current_exp['title']
            
            # Update location if found (always override with scraped data)
            if raw_data.get('location'):
                person.location = raw_data['location']
    
    
    def _build_query(self, person: Person, raw_data: Dict[str, Any]) -> str:
        """
        Build search query from template and person data.
        
        Replaces placeholders like {name}, {company}, {title} with actual values.
        Can also use generated search queries from raw_data.
        """
        # Use generated search queries if available
        if 'search_queries' in raw_data and raw_data['search_queries']:
            # Use the highest confidence query
            queries = raw_data['search_queries']
            if isinstance(queries, list) and queries:
                if isinstance(queries[0], dict) and 'query' in queries[0]:
                    return queries[0]['query']
                else:
                    return queries[0]
        
        # Fall back to template-based query
        if not self._query_templates:
            # Default query template
            if person.company:
                return f'"{person.name}" "{person.company}" email contact'
            else:
                return f'"{person.name}" email contact'
        
        # Use the first query template for backward compatibility
        query_template = self._query_templates[0]
        query = self._build_query_from_template(person, query_template, raw_data)
        
        return query.strip()
    
    def _build_query_from_template(self, person: Person, query_template: str, raw_data: Dict[str, Any]) -> str:
        """
        Build search query from a specific template and person data.
        
        Args:
            person: Person object with data to substitute
            query_template: Query template string with placeholders
            raw_data: Additional raw data for context
            
        Returns:
            Formatted query string
        """
        if not query_template:
            # Default query template
            if person.company:
                return f'"{person.name}" "{person.company}" email contact'
            else:
                return f'"{person.name}" email contact'
        
        # Replace placeholders
        query = query_template
        query = query.replace("{name}", person.name or "")
        query = query.replace("{company}", person.company or "")
        query = query.replace("{title}", person.title or "")
        query = query.replace("{location}", person.location or "")
        
        return query.strip()
    
    def describe(self) -> Dict[str, Any]:
        """
        Get flow description.
        
        Returns:
            Dictionary describing flow configuration
        """
        return {
            "name": self.name,
            "confidence_threshold": self.confidence_threshold,
            "steps": [
                {
                    "type": step.step_type,
                    "config": step.config
                }
                for step in self.steps
            ],
            "generators": self._generators,
            "searcher": self._searcher.name if self._searcher else None,
            "scrapers": self._scrapers,
            "validators": self._validators,
            "min_confidence": self._min_confidence
        }
    
    def __repr__(self) -> str:
        """String representation of flow"""
        return f"Flow(name='{self.name}', steps={len(self.steps)})"

