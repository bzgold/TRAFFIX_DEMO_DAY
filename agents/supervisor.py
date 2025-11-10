"""Supervisor Agent - Orchestrates workflow and routes tasks."""

from typing import Dict, Any, List, Literal
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json

from .base import BaseAgent
from utils.logger import get_logger
from utils.json_parser import safe_parse_json

logger = get_logger(__name__)


class SupervisorAgent(BaseAgent):
    """
    Supervisor Agent routes queries to appropriate specialized agents.
    
    Determines:
    - Report mode (quick/deep/pdf_reader)
    - Which agents to invoke
    - Task prioritization
    """
    
    def __init__(self, llm: ChatOpenAI = None):
        """Initialize Supervisor Agent."""
        super().__init__(
            name="Supervisor",
            role="Task Router and Orchestrator",
            llm=llm,
            temperature=0.3  # Lower temperature for consistent routing
        )
        
    def get_system_prompt(self) -> str:
        """Get supervisor system prompt."""
        return """You are the Supervisor Agent for TRAFFIX, a traffic analysis system.

Your responsibilities:
1. Analyze user queries to determine the appropriate report mode:
   - QUICK: Simple questions, daily digests, status updates
   - DEEP: Complex analysis, multi-section reports, trend analysis
   - PDF_READER: Document analysis, file upload queries

2. Route tasks to specialized agents:
   - Research Agent: Data gathering, SQL queries, API calls
   - Writer Agent: Report generation, narrative creation
   - Editor Agent: Quality checking, refinement
   - Evaluator Agent: Quality metrics, validation

3. Determine task parameters:
   - Region (District of Columbia or Virginia)
   - Time range for analysis
   - Specific data requirements

Return your routing decision as JSON with these fields:
{
    "mode": "quick|deep|pdf_reader",
    "region": "District of Columbia|Virginia",
    "time_range": {"start": "ISO datetime", "end": "ISO datetime"},
    "agents_required": ["research", "writer", "editor", "evaluator"],
    "priority": "high|medium|low",
    "reasoning": "Brief explanation"
}
"""
        
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process incoming request and determine routing.
        
        Args:
            state: Current workflow state containing:
                - query: User query string
                - mode (optional): Specified mode
                - region (optional): Specified region
                
        Returns:
            Updated state with routing decisions
        """
        query = state.get("query", "")
        specified_mode = state.get("mode")
        specified_region = state.get("region")
        
        logger.info(f"Supervisor processing query: {query[:100]}...")
        
        # If mode and region are already specified, validate and proceed
        if specified_mode and specified_region:
            routing = {
                "mode": specified_mode,
                "region": specified_region,
                "agents_required": self._get_default_agents(specified_mode),
                "priority": "medium",
                "reasoning": "User-specified parameters"
            }
        else:
            # Use LLM to determine routing
            routing = await self._determine_routing(query, specified_mode, specified_region)
            
        # Update state with routing decisions
        state.update({
            "mode": routing["mode"],
            "region": routing.get("region", specified_region or "Virginia"),
            "agents_required": routing["agents_required"],
            "priority": routing.get("priority", "medium"),
            "supervisor_reasoning": routing.get("reasoning", ""),
            "next_agent": routing["agents_required"][0] if routing["agents_required"] else "research"
        })
        
        logger.info(f"Routing: mode={routing['mode']}, region={routing['region']}, next={state['next_agent']}")
        
        return state
        
    async def _determine_routing(
        self,
        query: str,
        specified_mode: str = None,
        specified_region: str = None
    ) -> Dict[str, Any]:
        """Use LLM to determine routing strategy."""
        
        prompt = f"""Analyze this traffic analysis query and determine the routing:

Query: {query}

Specified Mode: {specified_mode or "Not specified"}
Specified Region: {specified_region or "Not specified"}

Consider:
- Query complexity (quick vs deep analysis needed)
- Time sensitivity
- Data requirements
- Region indicators (DC, Virginia, I-395, etc.)

Provide routing decision as JSON."""

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            routing = safe_parse_json(response.content, default_structure={
                "mode": specified_mode or "quick",
                "region": specified_region or "Virginia",
                "agents_required": ["research", "writer"],
                "priority": "medium",
                "reasoning": "Using default routing"
            })
            
            # Validate and apply defaults
            routing["mode"] = routing.get("mode", specified_mode or "quick")
            routing["region"] = routing.get("region", specified_region or "Virginia")
            routing["agents_required"] = routing.get(
                "agents_required",
                self._get_default_agents(routing["mode"])
            )
            
            return routing
            
        except Exception as e:
            logger.error(f"Routing determination failed: {e}")
            # Return safe defaults
            return {
                "mode": specified_mode or "quick",
                "region": specified_region or "Virginia",
                "agents_required": ["research", "writer"],
                "priority": "medium",
                "reasoning": "Using default routing due to error"
            }
            
    def _get_default_agents(self, mode: str) -> List[str]:
        """Get default agent sequence for a mode."""
        if mode == "quick":
            return ["research", "writer"]
        elif mode == "deep":
            return ["research", "writer", "editor", "evaluator"]
        elif mode == "pdf_reader":
            return ["research", "writer"]
        else:
            return ["research", "writer"]

