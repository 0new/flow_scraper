"""
Search query generator for creating search query candidates from person information.

This generator creates various search query candidates optimized for finding
contact information, social profiles, and other data about a person.
"""

import re
from typing import Dict, List, Any
from .base import BaseGenerator
from ..models import Person


class SearchQueriesGenerator(BaseGenerator):
    """
    Generates search query candidates from person information.
    
    Creates various search queries like:
    - "John Doe Acme Corp email"
    - "John Doe Acme Corp contact"
    - "John Doe Acme Corp LinkedIn"
    - etc.
    """
    
    name = "search_queries"
    description = "Generates search query candidates from person information"
    
    def __init__(self, query_templates: List[Dict[str, Any]] = None):
        """
        Initialize search queries generator.
        
        Args:
            query_templates: List of query templates. If None, uses default templates.
        """
        self.query_templates = query_templates or [
            {
                "template": '"{name}" "{company}" email',
                "confidence": 90,
                "description": "Name and company with email keyword"
            },
            {
                "template": '"{name}" "{company}" contact',
                "confidence": 85,
                "description": "Name and company with contact keyword"
            },
            {
                "template": '"{name}" "{company}" "{title}" email',
                "confidence": 95,
                "description": "Name, company, and title with email keyword"
            },
            {
                "template": '"{name}" "{company}" "{title}" contact',
                "confidence": 90,
                "description": "Name, company, and title with contact keyword"
            },
            {
                "template": '"{name}" "{company}" LinkedIn',
                "confidence": 80,
                "description": "Name and company with LinkedIn keyword"
            },
            {
                "template": '"{name}" "{company}" Twitter',
                "confidence": 75,
                "description": "Name and company with Twitter keyword"
            },
            {
                "template": '"{name}" "{company}" GitHub',
                "confidence": 70,
                "description": "Name and company with GitHub keyword"
            },
            {
                "template": '"{name}" "{company}" "{location}" email',
                "confidence": 85,
                "description": "Name, company, and location with email keyword"
            },
            {
                "template": '"{name}" "{company}" "{location}" contact',
                "confidence": 80,
                "description": "Name, company, and location with contact keyword"
            },
            {
                "template": '"{name}" "{title}" "{company}" email',
                "confidence": 90,
                "description": "Name, title, and company with email keyword"
            },
            {
                "template": '"{name}" "{title}" "{company}" contact',
                "confidence": 85,
                "description": "Name, title, and company with contact keyword"
            },
            {
                "template": '"{name}" email "{company}"',
                "confidence": 85,
                "description": "Name, email keyword, and company"
            },
            {
                "template": '"{name}" contact "{company}"',
                "confidence": 80,
                "description": "Name, contact keyword, and company"
            },
            {
                "template": '"{name}" "{company}" bio',
                "confidence": 70,
                "description": "Name and company with bio keyword"
            },
            {
                "template": '"{name}" "{company}" about',
                "confidence": 65,
                "description": "Name and company with about keyword"
            },
            {
                "template": '"{name}" "{company}" profile',
                "confidence": 70,
                "description": "Name and company with profile keyword"
            },
            {
                "template": '"{name}" "{company}" team',
                "confidence": 60,
                "description": "Name and company with team keyword"
            },
            {
                "template": '"{name}" "{company}" staff',
                "confidence": 60,
                "description": "Name and company with staff keyword"
            },
            {
                "template": '"{name}" "{company}" employee',
                "confidence": 60,
                "description": "Name and company with employee keyword"
            },
            {
                "template": '"{name}" "{company}" directory',
                "confidence": 55,
                "description": "Name and company with directory keyword"
            }
        ]
    
    async def _generate(self, person: Person) -> Dict[str, Any]:
        """Generate search query candidates"""
        if not person.name:
            return {"search_queries": []}
        
        # Generate queries from templates
        queries = []
        for template_info in self.query_templates:
            query = self._apply_template(template_info["template"], person)
            if query and self._is_valid_query(query):
                queries.append({
                    "query": query,
                    "template": template_info["template"],
                    "confidence": template_info["confidence"],
                    "description": template_info["description"]
                })
        
        # Sort by confidence (highest first)
        queries.sort(key=lambda x: x["confidence"], reverse=True)
        
        return {
            "search_queries": queries,
            "person_info": {
                "name": person.name,
                "company": person.company,
                "title": person.title,
                "location": person.location
            }
        }
    
    def _apply_template(self, template: str, person: Person) -> str:
        """Apply template to person information"""
        try:
            # Replace placeholders
            query = template
            query = query.replace("{name}", person.name or "")
            query = query.replace("{company}", person.company or "")
            query = query.replace("{title}", person.title or "")
            query = query.replace("{location}", person.location or "")
            
            # Clean up any remaining placeholders
            query = re.sub(r'\{[^}]+\}', '', query)
            
            # Clean up extra spaces and quotes
            query = re.sub(r'\s+', ' ', query)
            query = query.strip()
            
            # Remove empty quoted sections
            query = re.sub(r'""', '', query)
            query = re.sub(r'\s+', ' ', query)
            query = query.strip()
            
            return query
        except Exception:
            return ""
    
    def _is_valid_query(self, query: str) -> bool:
        """Check if query is valid"""
        if not query or len(query.strip()) < 5:
            return False
        
        # Must have at least one non-placeholder word
        words = query.split()
        if len(words) < 2:
            return False
        
        # Must not be just placeholders
        if all(word.startswith('{') and word.endswith('}') for word in words):
            return False
        
        return True
    
    def generate_queries_for_searcher(self, person: Person, searcher_type: str = "general") -> List[str]:
        """
        Generate queries optimized for a specific searcher type.
        
        Args:
            person: Person to generate queries for
            searcher_type: Type of searcher ("general", "google", "bing", "linkedin", "github")
            
        Returns:
            List of optimized queries
        """
        base_queries = self._generate({"name": person.name, "company": person.company, "title": person.title, "location": person.location})
        queries = [q["query"] for q in base_queries["search_queries"]]
        
        # Optimize for specific searcher types
        if searcher_type == "google":
            # Google works well with quoted phrases and specific keywords
            optimized = []
            for query in queries:
                if "email" in query.lower() or "contact" in query.lower():
                    optimized.append(query)
                elif "linkedin" in query.lower():
                    optimized.append(query)
            return optimized[:10]  # Limit for Google
            
        elif searcher_type == "bing":
            # Bing works well with natural language queries
            return queries[:15]
            
        elif searcher_type == "linkedin":
            # LinkedIn-specific queries
            linkedin_queries = []
            if person.name and person.company:
                linkedin_queries.append(f'"{person.name}" "{person.company}"')
            if person.name and person.title and person.company:
                linkedin_queries.append(f'"{person.name}" "{person.title}" "{person.company}"')
            return linkedin_queries
            
        elif searcher_type == "github":
            # GitHub-specific queries
            github_queries = []
            if person.name:
                github_queries.append(f'"{person.name}"')
            if person.name and person.company:
                github_queries.append(f'"{person.name}" "{person.company}"')
            return github_queries
            
        else:  # general
            return queries[:20]
