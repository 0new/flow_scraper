"""
Registry for flows and searchers.

Provides centralized registration and retrieval of flow configurations
and searcher instances.
"""

import logging
from typing import Dict, Optional

from .flow import Flow
from .searchers import BaseSearcher

logger = logging.getLogger(__name__)


class FlowRegistry:
    """
    Global registry for flows and searchers.
    
    Allows registering and retrieving pre-configured flows and custom searchers.
    """
    
    _flows: Dict[str, Flow] = {}
    _searchers: Dict[str, BaseSearcher] = {}
    
    @classmethod
    def register_flow(cls, name: str, flow: Flow) -> None:
        """
        Register a flow for later retrieval.
        
        Args:
            name: Flow name
            flow: Flow instance
        """
        cls._flows[name] = flow
        logger.debug(f"Registered flow: {name}")
    
    @classmethod
    def get_flow(cls, name: str) -> Optional[Flow]:
        """
        Get registered flow by name.
        
        Args:
            name: Flow name
            
        Returns:
            Flow instance or None if not found
        """
        flow = cls._flows.get(name)
        if not flow:
            logger.warning(f"Flow not found: {name}")
        return flow
    
    @classmethod
    def list_flows(cls) -> Dict[str, Flow]:
        """
        Get all registered flows.
        
        Returns:
            Dictionary of flow name → Flow instance
        """
        return dict(cls._flows)
    
    @classmethod
    def register_searcher(cls, name: str, searcher: BaseSearcher) -> None:
        """
        Register a custom searcher.
        
        Args:
            name: Searcher name
            searcher: BaseSearcher instance
        """
        cls._searchers[name] = searcher
        logger.debug(f"Registered searcher: {name}")
    
    @classmethod
    def get_searcher(cls, name: str) -> Optional[BaseSearcher]:
        """
        Get registered searcher by name.
        
        Args:
            name: Searcher name
            
        Returns:
            BaseSearcher instance or None if not found
        """
        searcher = cls._searchers.get(name)
        if not searcher:
            logger.warning(f"Searcher not found: {name}")
        return searcher
    
    @classmethod
    def list_searchers(cls) -> Dict[str, BaseSearcher]:
        """
        Get all registered searchers.
        
        Returns:
            Dictionary of searcher name → BaseSearcher instance
        """
        return dict(cls._searchers)
    
    @classmethod
    def clear(cls) -> None:
        """
        Clear all registrations (useful for testing).
        """
        cls._flows.clear()
        cls._searchers.clear()
        logger.debug("Cleared flow registry")
    
    @classmethod
    def register_default_flows(cls) -> None:
        """
        Register common flow patterns.
        
        This sets up predefined flows that can be used out of the box.
        """
        from .searchers import GoogleSearcher, BingSearcher, MultiSearcher
        
        # GitHub-focused flow (Bing only)
        github_flow = (Flow("github")
            .search_with("bing", query_template="{name} site:github.com", max_results=10)
            .scrape_with(["github"])
            .validate_with(min_confidence=0.8))
        cls.register_flow("github", github_flow)
        
        # Company website flow (Google preferred)
        company_flow = (Flow("company")
            .search_with("google", query_template='"{name}" "{company}" email contact', max_results=10)
            .scrape_with(["company_website", "email_patterns"])
            .validate_with(min_confidence=0.6))
        cls.register_flow("company", company_flow)
        
        # Aggressive multi-engine flow
        aggressive_flow = (Flow("aggressive")
            .search_with("multi", query_template='"{name}" "{company}" email', max_results=15)
            .scrape_with(["harvester", "github", "company_website"])
            .validate_with(min_confidence=0.5))
        cls.register_flow("aggressive", aggressive_flow)
        
        # Twitter-focused flow
        twitter_flow = (Flow("twitter")
            .search_with("google", query_template='"{name}" "{company}" twitter', max_results=10)
            .scrape_with(["nitter"])
            .validate_with(min_confidence=0.7))
        cls.register_flow("twitter", twitter_flow)
        
        # Email-only flow (lightweight)
        email_flow = (Flow("email_only")
            .search_with("google", query_template='"{name}" "{company}" email', max_results=5)
            .scrape_with(["email_patterns"])
            .validate_with(min_confidence=0.6))
        cls.register_flow("email_only", email_flow)
        
        logger.info(f"Registered {len(cls._flows)} default flows")

