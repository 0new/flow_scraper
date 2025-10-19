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
        self._searcher: Optional[BaseSearcher] = None
        self._scrapers: List[str] = []
        self._validators: List[str] = []
        
        # Configuration
        self._query_template: Optional[str] = None
        self._max_results: int = 10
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
        if isinstance(searcher, str):
            if searcher == "google":
                self._searcher = GoogleSearcher()
            elif searcher == "bing":
                self._searcher = BingSearcher()
            elif searcher == "serpapi":
                self._searcher = SerpAPISearcher()
            elif searcher == "multi":
                self._searcher = MultiSearcher()
            else:
                raise ValueError(f"Unknown searcher: {searcher}")
        else:
            self._searcher = searcher
        
        self._query_template = query_template
        self._max_results = max_results
        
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
        context = self._initial_context.copy()
        
        try:
            # Step 1: Generate (if generators configured)
            if self._generators:
                context = await self._execute_generate(person)
                logger.debug(f"Flow '{self.name}' generated candidates: {list(context.keys())}")
            
            # Step 2: Search (if searcher configured)
            if self._searcher:
                urls = await self._execute_search(person, context)
                if urls:
                    context['urls'] = urls
                    logger.debug(f"Flow '{self.name}' found {len(urls)} URLs from search")
                else:
                    logger.debug(f"No URLs found in search step for flow '{self.name}'")
            
            # Step 3: Scrape (if scrapers configured)
            if self._scrapers:
                result = await self._execute_scrape(person, context)
                logger.debug(
                    f"Flow '{self.name}' scraped: "
                    f"{len(result.emails)} emails, {len(result.social_profiles)} social profiles"
                )
                
                # Check confidence threshold for short-circuiting
                if result.confidence >= self.confidence_threshold:
                    logger.debug(f"Flow '{self.name}' reached confidence threshold: {result.confidence}")
                    return result
            
            # Step 4: Validate (if validators configured)
            if self._validators or self._min_confidence > 0:
                result = await self._execute_validate(result)
            
            return result
        
        except Exception as e:
            logger.error(f"Error executing flow '{self.name}': {e}")
            result.error = str(e)
            return result
    
    async def _execute_generate(self, person: Person) -> Dict[str, Any]:
        """Execute generation step"""
        context = {}
        
        for generator_name in self._generators:
            generator = registry.get_generator(generator_name)
            if not generator:
                logger.warning(f"Generator '{generator_name}' not found in registry")
                continue
            
            if not generator.can_generate(person):
                logger.debug(f"Generator '{generator_name}' cannot generate for {person.name}")
                continue
            
            try:
                generated_data = await generator.generate(person)
                context.update(generated_data)
                logger.debug(f"Generator '{generator_name}' generated: {list(generated_data.keys())}")
            except Exception as e:
                logger.error(f"Error in generator '{generator_name}': {e}")
        
        return context
    
    async def _execute_search(self, person: Person, context: Dict[str, Any]) -> List[str]:
        """Execute search step"""
        if not self._searcher:
            logger.warning(f"No searcher configured for flow '{self.name}'")
            return []
        
        # Build query from template or use generated queries
        query = self._build_query(person, context)
        if not query:
            logger.warning(f"Could not build query for flow '{self.name}'")
            return []
        
        # Execute search
        urls = await self._searcher.search(query, self._max_results)
        return urls
    
    async def _execute_scrape(self, person: Person, context: Dict[str, Any]) -> EnrichmentResult:
        """Execute scrape step using scrapers"""
        result = EnrichmentResult(source=f"flow:{self.name}")
        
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
                # Run scraper with context
                scraper_result = await scraper.scrape(person, context)
                
                # Merge results
                result = self._merge_results(result, scraper_result)
                logger.debug(f"Scraper '{scraper_name}' found: {len(scraper_result.emails)} emails, {len(scraper_result.social_profiles)} social profiles")
                
            except Exception as e:
                logger.error(f"Error in scraper '{scraper_name}': {e}")
        
        return result
    
    def _extract_basic_data(
        self,
        crawled_data: Dict[str, str],
        person: Person,
        result: EnrichmentResult
    ) -> EnrichmentResult:
        """
        Basic data extraction from crawled content.
        In a full implementation, this would delegate to configured scrapers.
        """
        import re
        from ..base_provider import BaseProvider
        
        # Simple email extraction
        for url, content in crawled_data.items():
            # Find email patterns
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, content)
            
            for email in emails:
                # Basic filtering
                email = email.lower()
                if not any(e.email == email for e in result.emails):
                    email_result = BaseProvider.create_email_result(
                        email=email,
                        source=f"flow:{self.name}",
                        confidence=50.0,  # Default confidence
                        metadata={"url": url}
                    )
                    result.emails.append(email_result)
        
        # Calculate overall confidence
        if result.emails:
            result.confidence = sum(e.confidence for e in result.emails) / len(result.emails)
        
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
    
    def _merge_results(self, result1: EnrichmentResult, result2: EnrichmentResult) -> EnrichmentResult:
        """Merge two EnrichmentResult objects"""
        # Merge emails (dedup by email address)
        existing_emails = {e.email: e for e in result1.emails}
        for email in result2.emails:
            if email.email not in existing_emails:
                result1.emails.append(email)
            else:
                # Update if higher confidence
                existing = existing_emails[email.email]
                if email.confidence > existing.confidence:
                    result1.emails[result1.emails.index(existing)] = email
        
        # Merge social profiles (dedup by platform and handle)
        existing_social = {(s.platform, s.handle): s for s in result1.social_profiles}
        for social in result2.social_profiles:
            key = (social.platform, social.handle)
            if key not in existing_social:
                result1.social_profiles.append(social)
            else:
                # Update if higher confidence
                existing = existing_social[key]
                if social.confidence > existing.confidence:
                    result1.social_profiles[result1.social_profiles.index(existing)] = social
        
        # Merge websites
        result1.websites.extend([w for w in result2.websites if w not in result1.websites])
        
        # Update confidence
        all_confidences = []
        if result1.emails:
            all_confidences.extend([e.confidence for e in result1.emails])
        if result1.social_profiles:
            all_confidences.extend([s.confidence for s in result1.social_profiles])
        
        if all_confidences:
            result1.confidence = sum(all_confidences) / len(all_confidences)
        
        return result1
    
    def _build_query(self, person: Person, context: Dict[str, Any]) -> str:
        """
        Build search query from template and person data.
        
        Replaces placeholders like {name}, {company}, {title} with actual values.
        Can also use generated search queries from context.
        """
        # Use generated search queries if available
        if 'search_queries' in context and context['search_queries']:
            # Use the highest confidence query
            queries = context['search_queries']
            if isinstance(queries, list) and queries:
                if isinstance(queries[0], dict) and 'query' in queries[0]:
                    return queries[0]['query']
                else:
                    return queries[0]
        
        # Fall back to template-based query
        if not self._query_template:
            # Default query template
            if person.company:
                return f'"{person.name}" "{person.company}" email contact'
            else:
                return f'"{person.name}" email contact'
        
        # Replace placeholders
        query = self._query_template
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

