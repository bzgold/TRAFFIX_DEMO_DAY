"""
Tavily API Client
Wrapper for Tavily search API to fetch real-time news and web information.
"""

import os
from typing import Dict, Any, List, Optional
from tavily import TavilyClient as BaseTavilyClient
from utils.logger import get_logger

logger = get_logger(__name__)


class TavilyClient:
    """
    Wrapper for Tavily API client with TRAFFIX-specific methods.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Tavily client.
        
        Args:
            api_key: Tavily API key (defaults to TAVILY_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("TAVILY_API_KEY")
        if not self.api_key:
            logger.warning("Tavily API key not found. News search will not work.")
            self.client = None
        else:
            self.client = BaseTavilyClient(api_key=self.api_key)
    
    async def search(
        self,
        query: str,
        max_results: int = 10,
        search_depth: str = "basic",
        include_domains: Optional[List[str]] = None,
        exclude_domains: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Search for news and web content.
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            search_depth: "basic" or "advanced"
            include_domains: Optional list of domains to include
            exclude_domains: Optional list of domains to exclude
            
        Returns:
            Dictionary with search results
        """
        if not self.client:
            logger.error("Tavily client not initialized")
            return {"results": [], "query": query}
        
        try:
            logger.info(f"Tavily search: {query}")
            
            # Perform search
            response = self.client.search(
                query=query,
                max_results=max_results,
                search_depth=search_depth,
                include_domains=include_domains,
                exclude_domains=exclude_domains
            )
            
            logger.info(f"Tavily returned {len(response.get('results', []))} results")
            return response
            
        except Exception as e:
            logger.error(f"Tavily search error: {e}")
            return {"results": [], "query": query, "error": str(e)}
    
    async def search_news(
        self,
        query: str,
        region: str = "Virginia",
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for news articles related to traffic and transportation.
        
        Args:
            query: Search query
            region: Region to focus on ("Virginia", "District of Columbia", or "All")
            max_results: Maximum number of results
            
        Returns:
            List of news articles
        """
        # Build region-aware query
        region_str = f"{region}" if region != "All" else "DC Virginia Maryland"
        full_query = f"{query} {region_str} traffic transportation"
        
        # Search with news-focused domains
        news_domains = [
            "wtop.com",
            "wusa9.com",
            "nbcwashington.com",
            "washingtonpost.com",
            "dcist.com",
            "vdot.virginia.gov"
        ]
        
        response = await self.search(
            query=full_query,
            max_results=max_results,
            search_depth="basic",
            include_domains=news_domains
        )
        
        return response.get("results", [])
    
    async def search_context(
        self,
        query: str,
        region: str,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """
        Search for contextual information to support traffic analysis.
        
        Args:
            query: What to search for
            region: Geographic region
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            Contextual search results
        """
        # Build temporal query
        temporal_query = f"{query} {region} after:{start_date} before:{end_date}"
        
        return await self.search(
            query=temporal_query,
            max_results=5,
            search_depth="advanced"
        )

