"""Research Agent - Gathers and analyzes traffic data."""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from tavily import TavilyClient
import os
import json

from .base import BaseAgent
from data.queries import TrafficQueries
from utils.logger import get_logger
from utils.json_parser import safe_parse_json

logger = get_logger(__name__)


class ResearchAgent(BaseAgent):
    """
    Research Agent gathers data from multiple sources:
    - PostgreSQL (events, weather, trips)
    - Tavily API (news, context)
    - Vector store (historical context)
    """
    
    def __init__(self, llm: ChatOpenAI = None):
        """Initialize Research Agent."""
        super().__init__(
            name="Research Agent",
            role="Data Analyst and Information Gatherer",
            llm=llm,
            temperature=0.3
        )
        
        # Initialize data sources
        self.traffic_queries = TrafficQueries()
        
        # Initialize Tavily client
        tavily_key = os.getenv("TAVILY_API_KEY")
        self.tavily_client = TavilyClient(api_key=tavily_key) if tavily_key else None
        
    def get_system_prompt(self) -> str:
        """Get research agent system prompt."""
        return """You are the Research Agent for TRAFFIX, a traffic analysis system.

Your responsibilities:
1. Gather relevant traffic data from PostgreSQL:
   - Events (incidents, roadwork, crashes)
   - Weather conditions
   - Trip metrics (volume, reliability, efficiency)

2. Search for contextual information using Tavily:
   - Recent news about traffic incidents
   - Special events affecting traffic
   - Weather reports
   - Road construction announcements

3. Synthesize findings into structured context:
   - Key patterns and anomalies
   - Correlations between data sources
   - Relevant external factors

Provide comprehensive context for the Writer Agent to create narratives.
Focus on answering: WHY did traffic patterns change?
"""
        
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Gather research data based on query.
        
        Args:
            state: Workflow state containing query, region, mode
            
        Returns:
            Updated state with research_data
        """
        query = state.get("query", "")
        region = state.get("region", "Virginia")
        mode = state.get("mode", "quick")
        
        logger.info(f"Research Agent gathering data for region: {region}")
        
        # Determine time range
        time_range = self._extract_time_range(query, state)
        start_time = time_range["start"]
        end_time = time_range["end"]
        
        # Gather data from multiple sources
        research_data = {
            "query": query,
            "region": region,
            "time_range": time_range,
            "sources": {}
        }
        
        try:
            # 1. Get integrated traffic data
            integrated_data = await self.traffic_queries.get_integrated_data(
                region=region,
                start_time=start_time,
                end_time=end_time
            )
            research_data["sources"]["database"] = integrated_data
            
            # 2. Get event statistics
            event_stats = await self.traffic_queries.get_event_statistics(
                region=region,
                start_time=start_time,
                end_time=end_time
            )
            research_data["sources"]["event_statistics"] = event_stats
            
            # 3. Get congestion hotspots
            hotspots = await self.traffic_queries.get_congestion_hotspots(
                region=region,
                start_time=start_time,
                end_time=end_time
            )
            research_data["sources"]["hotspots"] = hotspots
            
            # 4. Search Tavily for contextual information (if available)
            if self.tavily_client and mode == "deep":
                tavily_results = await self._search_tavily(query, region, start_time, end_time)
                research_data["sources"]["tavily"] = tavily_results
                
            # 5. Synthesize findings using LLM
            synthesis = await self._synthesize_findings(research_data, query)
            research_data["synthesis"] = synthesis
            
            logger.info(f"Research completed: {len(integrated_data['events'])} events, "
                       f"{len(integrated_data['trips'])} trip records")
            
        except Exception as e:
            logger.error(f"Research failed: {e}")
            research_data["error"] = str(e)
            research_data["synthesis"] = {
                "summary": "Data gathering encountered errors. Using available data.",
                "key_findings": [],
                "anomalies": []
            }
            
        state["research_data"] = research_data
        state["next_agent"] = "writer"
        
        return state
        
    def _extract_time_range(self, query: str, state: Dict[str, Any]) -> Dict[str, datetime]:
        """Extract or infer time range from query."""
        # Check if time range is in state
        if "time_range" in state:
            return state["time_range"]
            
        # Default to last 24 hours
        end_time = datetime.now()
        start_time = end_time - timedelta(days=1)
        
        # Simple keyword detection (could be enhanced with NLP)
        query_lower = query.lower()
        
        if "yesterday" in query_lower:
            end_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            start_time = end_time - timedelta(days=1)
        elif "last week" in query_lower or "past week" in query_lower:
            end_time = datetime.now()
            start_time = end_time - timedelta(days=7)
        elif "last month" in query_lower or "past month" in query_lower:
            end_time = datetime.now()
            start_time = end_time - timedelta(days=30)
        elif "today" in query_lower:
            start_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            end_time = datetime.now()
            
        return {
            "start": start_time,
            "end": end_time,
            "description": f"{start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}"
        }
        
    async def _search_tavily(
        self,
        query: str,
        region: str,
        start_time: datetime,
        end_time: datetime
    ) -> Dict[str, Any]:
        """Search Tavily for contextual information."""
        try:
            # Construct search query
            search_query = f"traffic {region} {query} {start_time.strftime('%Y-%m-%d')}"
            
            # Search Tavily
            results = self.tavily_client.search(
                query=search_query,
                search_depth="advanced",
                max_results=5
            )
            
            logger.info(f"Tavily search returned {len(results.get('results', []))} results")
            
            return {
                "query": search_query,
                "results": results.get("results", []),
                "answer": results.get("answer", "")
            }
            
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            return {
                "query": search_query,
                "results": [],
                "error": str(e)
            }
            
    async def _synthesize_findings(
        self,
        research_data: Dict[str, Any],
        query: str
    ) -> Dict[str, Any]:
        """Use LLM to synthesize research findings."""
        
        # Prepare context summary
        sources = research_data["sources"]
        db_data = sources.get("database", {})
        stats = sources.get("event_statistics", [])
        hotspots = sources.get("hotspots", [])
        
        context = f"""
Research Context:
- Query: {query}
- Region: {research_data['region']}
- Time Range: {research_data['time_range']['description']}

Data Summary:
- Events: {db_data.get('metadata', {}).get('event_count', 0)}
- Trip Records: {db_data.get('metadata', {}).get('trip_records', 0)}
- Weather Records: {db_data.get('metadata', {}).get('weather_records', 0)}

Event Statistics:
{json.dumps(stats[:5], indent=2)}

Congestion Hotspots:
{json.dumps(hotspots[:5], indent=2)}
"""
        
        if "tavily" in sources:
            tavily_data = sources["tavily"]
            context += f"\n\nExternal Context:\n{tavily_data.get('answer', '')}"
            
        prompt = f"""Analyze this traffic research data and provide synthesis:

{context}

Provide:
1. Summary of key patterns
2. Notable anomalies or changes
3. Potential causes for congestion changes
4. Correlations between weather, events, and traffic

Return as JSON with fields: summary, key_findings (list), anomalies (list), correlations (list)
"""

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            synthesis = safe_parse_json(response.content, default_structure={
                "summary": "Analysis in progress",
                "key_findings": [],
                "anomalies": [],
                "correlations": []
            })
            return synthesis
        except Exception as e:
            logger.error(f"Synthesis failed: {e}")
            return {
                "summary": "Analysis in progress",
                "key_findings": [],
                "anomalies": [],
                "correlations": []
            }

