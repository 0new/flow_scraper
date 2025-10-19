import asyncio
import time
from typing import List, Dict, Type, Optional
import logging
import yaml
from pathlib import Path

from .models import Person, AggregatedResult, EnrichmentResult, ProcessingStatus
from .base_provider import BaseProvider
from storage.database import Database
from utils.discovery import ProviderDiscovery

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Main enrichment orchestrator.
    Coordinates providers in waterfall pattern with confidence-based cutoff.
    """
    
    def __init__(self, config_path: str = "config/providers.yml", db_path: str = "enrichment.db"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.db = Database(db_path)
        
        # Provider registry
        self.providers: Dict[str, BaseProvider] = {}
        self.provider_order: List[str] = []
        
        # Statistics
        self.stats = {
            'total_persons': 0,
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'total_time': 0.0
        }
    
    def _load_config(self) -> Dict:
        """Load configuration from YAML"""
        if not self.config_path.exists():
            logger.warning(f"Config not found: {self.config_path}, using defaults")
            return self._get_default_config()
        
        with open(self.config_path) as f:
            return yaml.safe_load(f) or {}
    
    def _get_default_config(self) -> Dict:
        """Default configuration"""
        return {
            'confidence_threshold': 50,
            'max_providers_per_tier': 3,
            'timeout_per_provider': 30,
            'concurrent_persons': 10,
            'providers': {
                'tier_1': [],  # Premium APIs
                'tier_2': [],  # Apify
                'tier_3': [],  # Open web search
                'tier_4': [],  # Core scrapers
                'tier_5': [],  # Custom
                'tier_6': []   # Inference
            }
        }
    
    async def initialize(self):
        """Initialize orchestrator"""
        await self.db.init()
        self._load_providers()
        logger.info(f"Orchestrator initialized with {len(self.providers)} providers")
    
    def _load_providers(self):
        """Load and register providers"""
        # Load tier configurations
        tier_config = self.config.get('providers', {})
        
        # Load Tier 4 core scrapers
        self._load_tier4_scrapers()
        
        # Load custom scrapers (Tier 5) via auto-discovery
        try:
            custom_providers = ProviderDiscovery.discover_providers('providers/custom')
            for name, provider_class in custom_providers.items():
                try:
                    provider_instance = provider_class()
                    self.providers[name] = provider_instance
                    logger.info(f"Loaded custom provider: {name}")
                except Exception as e:
                    logger.error(f"Failed to instantiate custom provider {name}: {e}")
        except Exception as e:
            logger.debug(f"No custom providers loaded: {e}")
        
        # Build provider execution order based on config
        self.provider_order = []
        for tier in ['tier_1', 'tier_2', 'tier_3', 'tier_4', 'tier_5', 'tier_6']:
            if tier in tier_config:
                enabled_providers = tier_config[tier]
                if enabled_providers:  # Only add non-empty lists
                    self.provider_order.extend(enabled_providers)
        
        logger.info(f"Loaded {len(self.providers)} providers")
        logger.info(f"Provider execution order: {self.provider_order}")
    
    def _load_tier4_scrapers(self):
        """Load Tier 4 core scrapers"""
        try:
            # Import and instantiate Tier 4 scrapers
            from providers.scrapers.harvester import HarvesterProvider
            from providers.scrapers.github import GitHubProvider
            from providers.scrapers.company_website import CompanyWebsiteProvider
            from providers.scrapers.nitter import NitterProvider
            from providers.scrapers.email_patterns import EmailPatternProvider
            
            # Get provider-specific settings
            provider_settings = self.config.get('provider_settings', {})
            
            # Instantiate providers
            scrapers = {
                'harvester': HarvesterProvider(
                    sources=provider_settings.get('harvester', {}).get('sources', 'google,bing'),
                    rate_limit=provider_settings.get('harvester', {}).get('rate_limit', 1)
                ),
                'github': GitHubProvider(
                    max_repos=provider_settings.get('github', {}).get('max_repos', 10)
                ),
                'company_website': CompanyWebsiteProvider(
                    use_playwright=provider_settings.get('company_website', {}).get('use_playwright', True),
                    timeout=provider_settings.get('company_website', {}).get('timeout', 30)
                ),
                'nitter': NitterProvider(
                    timeout=provider_settings.get('nitter', {}).get('timeout', 15)
                ),
                'email_patterns': EmailPatternProvider(
                    generate_patterns=provider_settings.get('email_patterns', {}).get('generate_patterns', 15),
                    smtp_check=provider_settings.get('email_patterns', {}).get('smtp_check', True),
                    catch_all_detection=provider_settings.get('email_patterns', {}).get('catch_all_detection', True)
                ),
            }
            
            self.providers.update(scrapers)
            logger.info(f"Loaded {len(scrapers)} Tier 4 core scrapers")
            
        except Exception as e:
            logger.error(f"Error loading Tier 4 scrapers: {e}")
            logger.exception(e)
    
    def register_provider(self, name: str, provider: BaseProvider):
        """Register a provider instance"""
        self.providers[name] = provider
        logger.debug(f"Registered provider: {name}")
    
    async def process_batch(self, persons: List[Person]) -> List[AggregatedResult]:
        """
        Process batch of persons with concurrent execution.
        
        Returns:
            List of aggregated enrichment results
        """
        self.stats['total_persons'] += len(persons)
        
        # Insert into database
        await self.db.insert_persons(persons)
        
        # Process concurrently
        batch_size = self.config.get('concurrent_persons', 10)
        results = []
        
        for i in range(0, len(persons), batch_size):
            batch = persons[i:i + batch_size]
            batch_results = await asyncio.gather(
                *[self._enrich_person(p) for p in batch],
                return_exceptions=True
            )
            
            for result in batch_results:
                if isinstance(result, Exception):
                    logger.error(f"Error enriching person: {result}")
                else:
                    results.append(result)
        
        return results
    
    async def run_with_flow(self, person: Person, flow) -> EnrichmentResult:
        """
        Execute a specific flow for a person.
        
        Args:
            person: Person to enrich
            flow: Flow instance or flow name from registry
            
        Returns:
            EnrichmentResult from flow execution
        """
        from core.flow.flow import Flow
        from core.flow.registry import FlowRegistry
        
        # Resolve flow by name if string provided
        if isinstance(flow, str):
            flow_instance = FlowRegistry.get_flow(flow)
            if not flow_instance:
                raise ValueError(f"Flow not found in registry: {flow}")
            flow = flow_instance
        
        # Execute flow
        logger.info(f"Running flow '{flow.name}' for {person.name}")
        result = await flow.execute(person)
        
        # Save to database if initialized
        try:
            await self.db.save_enrichment_log(
                person.id,
                f"flow:{flow.name}",
                result
            )
        except Exception as e:
            logger.debug(f"Could not save flow result to database: {e}")
        
        return result
    
    async def run_with_flows(self, person: Person, flows: List) -> AggregatedResult:
        """
        Run multiple flows for a person and merge results.
        
        Args:
            person: Person to enrich
            flows: List of Flow instances or flow names
            
        Returns:
            AggregatedResult with merged data from all flows
        """
        from .models import AggregatedResult
        
        aggregated = AggregatedResult(person=person)
        
        for flow in flows:
            try:
                result = await self.run_with_flow(person, flow)
                
                # Get flow name for tracking
                flow_name = flow if isinstance(flow, str) else flow.name
                
                # Merge results
                aggregated = self._merge_results(aggregated, result, f"flow:{flow_name}")
                
                # Check if we've met confidence threshold
                if aggregated.total_confidence >= self.config.get('confidence_threshold', 50):
                    logger.debug(
                        f"Reached confidence threshold with flow '{flow_name}': "
                        f"{aggregated.total_confidence}"
                    )
                    break
            
            except Exception as e:
                logger.error(f"Error running flow for {person.name}: {e}")
        
        return aggregated
    
    async def process_batch_with_flow(
        self,
        persons: List[Person],
        flow
    ) -> List[EnrichmentResult]:
        """
        Process batch of persons using a specific flow.
        
        Args:
            persons: List of persons to enrich
            flow: Flow instance or flow name
            
        Returns:
            List of EnrichmentResults
        """
        self.stats['total_persons'] += len(persons)
        
        # Process concurrently
        batch_size = self.config.get('concurrent_persons', 10)
        results = []
        
        for i in range(0, len(persons), batch_size):
            batch = persons[i:i + batch_size]
            batch_results = await asyncio.gather(
                *[self.run_with_flow(p, flow) for p in batch],
                return_exceptions=True
            )
            
            for result in batch_results:
                if isinstance(result, Exception):
                    logger.error(f"Error enriching person: {result}")
                else:
                    results.append(result)
                    self.stats['processed'] += 1
                    if result.is_successful():
                        self.stats['successful'] += 1
        
        return results
    
    async def _enrich_person(self, person: Person) -> AggregatedResult:
        """
        Enrich a single person using waterfall strategy.
        
        Tries providers in order until confidence threshold is met.
        """
        start_time = time.time()
        
        try:
            # Mark as in-progress
            await self.db.update_person_status(
                person.id,
                ProcessingStatus.IN_PROGRESS
            )
            
            # Aggregate results
            aggregated = AggregatedResult(person=person)
            
            # Try each provider in order
            for provider_name in self.provider_order:
                if provider_name not in self.providers:
                    logger.debug(f"Provider not available: {provider_name}")
                    continue
                
                provider = self.providers[provider_name]
                
                # Skip if provider can't handle this person
                if not provider.can_handle(person):
                    continue
                
                try:
                    # Run provider with timeout
                    timeout = self.config.get('timeout_per_provider', 30)
                    result = await asyncio.wait_for(
                        provider.scrape(person),
                        timeout=timeout
                    )
                    
                    # Save to log
                    await self.db.save_enrichment_log(
                        person.id,
                        provider_name,
                        result
                    )
                    
                    # Merge results
                    aggregated = self._merge_results(aggregated, result, provider_name)
                    
                    logger.debug(
                        f"Provider {provider_name} found: "
                        f"{len(result.emails)} emails, "
                        f"{len(result.social_profiles)} social profiles"
                    )
                    
                    # Check if we've met confidence threshold
                    if aggregated.total_confidence >= self.config.get('confidence_threshold', 50):
                        logger.debug(
                            f"Reached confidence threshold for {person.linkedin_url}: "
                            f"{aggregated.total_confidence}"
                        )
                        break
                
                except asyncio.TimeoutError:
                    logger.warning(f"Provider {provider_name} timeout for {person.linkedin_url}")
                except Exception as e:
                    logger.error(f"Provider {provider_name} error: {e}")
            
            # Save final result
            await self.db.save_aggregated_result(aggregated)
            
            # Mark as completed
            await self.db.update_person_status(
                person.id,
                ProcessingStatus.COMPLETED
            )
            
            # Update stats
            self.stats['processed'] += 1
            if aggregated.emails or aggregated.social_profiles:
                self.stats['successful'] += 1
            
            aggregated.processing_time = time.time() - start_time
            return aggregated
        
        except Exception as e:
            logger.error(f"Error enriching {person.linkedin_url}: {e}")
            await self.db.update_person_status(person.id, ProcessingStatus.FAILED)
            self.stats['processed'] += 1
            self.stats['failed'] += 1
            
            return AggregatedResult(person=person)
    
    def _merge_results(
        self,
        aggregated: AggregatedResult,
        new_result: EnrichmentResult,
        provider_name: str
    ) -> AggregatedResult:
        """
        Merge new provider result into aggregated result.
        Handles deduplication and confidence updates.
        """
        # Add provider to list
        aggregated.providers_run.append(provider_name)
        
        # Merge emails (dedup by email address)
        existing_emails = {e.email: e for e in aggregated.emails}
        for email in new_result.emails:
            if email.email not in existing_emails:
                aggregated.emails.append(email)
            else:
                # Update if higher confidence
                existing = existing_emails[email.email]
                if email.confidence > existing.confidence:
                    aggregated.emails[aggregated.emails.index(existing)] = email
        
        # Merge twitter handles (dedup by handle)
        existing_social = {(s.platform, s.handle): s for s in aggregated.social_profiles}
        for social in new_result.social_profiles:
            key = (social.platform, social.handle)
            if key not in existing_social:
                aggregated.social_profiles.append(social)
            else:
                # Update if higher confidence
                existing = existing_social[key]
                if social.confidence > existing.confidence:
                    aggregated.social_profiles[aggregated.social_profiles.index(existing)] = social
        
        # Merge websites
        aggregated.websites.extend([w for w in new_result.websites if w not in aggregated.websites])
        
        # Calculate aggregate confidence
        scores = []
        if aggregated.emails:
            scores.extend([e.confidence for e in aggregated.emails])
        if aggregated.social_profiles:
            scores.extend([s.confidence for s in aggregated.social_profiles])
        
        if scores:
            aggregated.total_confidence = sum(scores) / len(scores)
        
        return aggregated
    
    async def get_results(self) -> List[AggregatedResult]:
        """Get all enriched results from database"""
        return await self.db.get_aggregated_results()
    
    def get_stats(self) -> Dict:
        """Get processing statistics"""
        return {
            **self.stats,
            'providers_loaded': len(self.providers),
            'success_rate': (
                self.stats['successful'] / self.stats['processed']
                if self.stats['processed'] > 0 else 0
            )
        }
