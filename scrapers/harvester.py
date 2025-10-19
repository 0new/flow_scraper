"""
theHarvester CLI wrapper for email discovery.
Uses the powerful OSINT tool to aggregate emails from 30+ sources.
"""

import asyncio
import subprocess
import re
import logging
from typing import List
from pathlib import Path

from core.base_provider import BaseProvider
from core.models import Person, EnrichmentResult
from utils.helpers import EmailExtractor, DomainExtractor

logger = logging.getLogger(__name__)


class HarvesterProvider(BaseProvider):
    """
    Wrapper around theHarvester CLI tool.
    Aggregates emails from Google, Bing, Hunter, etc.
    """
    
    name = "harvester"
    description = "theHarvester OSINT aggregation"
    tier = 4
    data_types = ["email"]
    
    def __init__(self, sources: str = "google,bing,yahoo", rate_limit: int = 1):
        """
        Args:
            sources: Comma-separated sources (google, bing, yahoo, hunter, etc.)
            rate_limit: Rate limit between queries
        """
        self.sources = sources
        self.rate_limit = rate_limit
    
    async def _scrape(self, person: Person) -> EnrichmentResult:
        """
        Run theHarvester for person's domain/company.
        """
        try:
            # Extract domain from company name or LinkedIn
            domain = self._extract_domain(person)
            
            if not domain:
                return self.create_result(error="No domain found for person")
            
            # Run theHarvester
            emails = await self._run_harvester(domain)
            
            if not emails:
                return self.create_result()
            
            # Filter emails by person name
            relevant_emails = self._filter_emails(emails, person)
            
            # Create EmailResult objects
            email_results = []
            for email in relevant_emails:
                email_results.append(
                    self.create_email_result(
                        email=email,
                        source="harvester",
                        confidence=60.0,  # Medium confidence from aggregation
                        verified=False
                    )
                )
            
            confidence = 60.0 if email_results else 0.0
            
            return self.create_result(
                emails=email_results,
                confidence=confidence,
                raw_data={'domain': domain, 'total_found': len(emails)}
            )
        
        except Exception as e:
            logger.error(f"Harvester error: {e}")
            return self.create_result(error=str(e))
    
    def _extract_domain(self, person: Person) -> str:
        """Extract domain from person info"""
        # Try to extract from company name
        if person.company:
            # Simple heuristic: company name to domain
            domain = person.company.lower()
            domain = re.sub(r'[^a-z0-9]', '', domain)
            # Try common patterns
            potential_domains = [
                f"{domain}.com",
                f"{domain}.io",
                f"{domain}.co"
            ]
            # For now, just use .com
            return potential_domains[0]
        
        return ""
    
    async def _run_harvester(self, domain: str) -> List[str]:
        """
        Run theHarvester CLI and parse output.
        
        Returns:
            List of discovered emails
        """
        try:
            # Check if theHarvester is installed
            check_cmd = ["which", "theHarvester"]
            result = subprocess.run(check_cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.warning("theHarvester not installed. Install with: pip install theHarvester")
                return []
            
            # Run theHarvester
            # Command: theHarvester -d domain.com -b google,bing -l 100
            cmd = [
                "theHarvester",
                "-d", domain,
                "-b", self.sources,
                "-l", "100",  # Limit results
            ]
            
            logger.debug(f"Running: {' '.join(cmd)}")
            
            # Run async to not block
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=60
            )
            
            output = stdout.decode('utf-8', errors='ignore')
            
            # Parse emails from output
            emails = EmailExtractor.extract_emails(output)
            
            logger.debug(f"theHarvester found {len(emails)} emails for {domain}")
            
            return emails
        
        except asyncio.TimeoutError:
            logger.warning(f"theHarvester timeout for {domain}")
            return []
        except Exception as e:
            logger.error(f"theHarvester execution error: {e}")
            return []
    
    def _filter_emails(self, emails: List[str], person: Person) -> List[str]:
        """
        Filter emails to find relevant ones for person.
        
        Looks for emails matching person's name patterns.
        """
        if not person.name:
            return emails[:5]  # Return top 5 if no name
        
        # Parse name
        name_parts = person.name.lower().split()
        if len(name_parts) < 2:
            return emails[:5]
        
        first_name = name_parts[0]
        last_name = name_parts[-1]
        
        # Filter emails containing name
        relevant = []
        for email in emails:
            local_part = email.split('@')[0].lower()
            
            # Check if email contains first or last name
            if first_name in local_part or last_name in local_part:
                relevant.append(email)
        
        # If none found, return top 5 general emails
        return relevant if relevant else emails[:5]

