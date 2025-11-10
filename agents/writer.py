"""Writer Agent - Generates narrative reports and insights."""

from typing import Dict, Any
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json

from .base import BaseAgent
from utils.logger import get_logger
from utils.config_loader import get_config
from utils.json_parser import safe_parse_json

logger = get_logger(__name__)


class WriterAgent(BaseAgent):
    """
    Writer Agent creates compelling narratives explaining traffic patterns.
    
    Generates:
    - Quick summaries (daily digests)
    - Deep reports (multi-section analysis)
    - Executive summaries
    """
    
    def __init__(self, llm: ChatOpenAI = None):
        """Initialize Writer Agent."""
        super().__init__(
            name="Writer Agent",
            role="Storyteller and Report Generator",
            llm=llm,
            temperature=0.7  # Higher temperature for creative writing
        )
        
        self.config = get_config()
        
    def get_system_prompt(self) -> str:
        """Get writer agent system prompt."""
        return """You are the Writer Agent for TRAFFIX, a traffic analysis storytelling system.

Your responsibilities:
1. Transform research data into compelling narratives
2. Explain WHY traffic patterns changed, not just WHAT happened
3. Connect data points to tell a coherent story
4. Write for diverse audiences: analysts, planners, operations managers

Writing Guidelines:
- Lead with insights, not data
- Use clear, jargon-free language
- Include specific numbers and locations for credibility
- Explain causality and correlations
- Provide actionable context

Report Formats:
- QUICK MODE: 300-500 words, key insight + supporting data
- DEEP MODE: 1500-3000 words, multiple sections with detailed analysis
- PDF READER MODE: Q&A style responses with document citations

Always ground claims in the research data provided.
"""
        
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate report based on research data.
        
        Args:
            state: Workflow state containing research_data, mode, query
            
        Returns:
            Updated state with generated_report
        """
        query = state.get("query", "")
        mode = state.get("mode", "quick")
        research_data = state.get("research_data", {})
        region = state.get("region", "Virginia")
        detail_level = state.get("detail_level", "manager")  # executive, manager, analyst
        
        logger.info(f"Writer Agent generating {mode} report for {region} (detail: {detail_level})")
        
        try:
            if mode == "quick":
                report = await self._generate_quick_report(query, research_data, region, detail_level)
            elif mode == "deep":
                report = await self._generate_deep_report(query, research_data, region)
            elif mode == "pdf_reader":
                report = await self._generate_pdf_analysis(query, research_data, region)
            else:
                report = await self._generate_quick_report(query, research_data, region, detail_level)
                
            state["generated_report"] = report
            state["next_agent"] = "editor" if mode == "deep" else "complete"
            
            logger.info(f"Report generated: {len(report.get('content', ''))} characters")
            
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            state["generated_report"] = {
                "title": "Error Generating Report",
                "content": f"An error occurred: {str(e)}",
                "error": True
            }
            state["next_agent"] = "complete"
            
        return state
        
    async def _generate_quick_report(
        self,
        query: str,
        research_data: Dict[str, Any],
        region: str,
        detail_level: str = "manager"
    ) -> Dict[str, Any]:
        """Generate quick mode report (daily digest) with specified detail level."""
        
        synthesis = research_data.get("synthesis", {})
        db_data = research_data.get("sources", {}).get("database", {})
        time_range = research_data.get("time_range", {})
        
        # Get detail level config
        detail_config = self.config.get("detail_levels", {}).get(detail_level, {})
        max_words = detail_config.get("max_words", 300)
        max_sentences = detail_config.get("max_sentences", None)
        tone = detail_config.get("tone", "balanced")
        
        # Adjust instructions based on detail level
        if detail_level == "executive":
            length_instruction = f"Write {max_sentences} concise sentences ONLY"
            style_instruction = "Use executive business tone. Be extremely concise and focus on business impact."
        elif detail_level == "analyst":
            length_instruction = f"Write up to {max_words} words with deep technical analysis"
            style_instruction = "Use technical analyst tone. Include numeric comparisons, percentages, and detailed causality."
        else:  # manager
            length_instruction = f"Write approximately {max_words} words"
            style_instruction = "Use balanced tone with actionable insights and context."
        
        prompt = f"""Generate a traffic analysis report:

Query: {query}
Region: {region}
Time Period: {time_range.get('description', 'Recent')}
Detail Level: {detail_level.upper()}

Research Findings:
{json.dumps(synthesis, indent=2)}

Key Metrics:
- Total Events: {db_data.get('metadata', {}).get('event_count', 0)}
- Trip Records: {db_data.get('metadata', {}).get('trip_records', 0)}

Instructions:
- {length_instruction}
- {style_instruction}
- Opens with the most important insight
- Explains WHY traffic patterns changed
- Cites specific data points
- Provides context for decision-making

Return JSON with fields:
{{
    "title": "Report title",
    "summary": "One-sentence summary",
    "content": "Full report text",
    "key_insights": ["insight 1", "insight 2", "insight 3"],
    "recommendations": ["recommendation 1", "recommendation 2"]
}}
"""

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        report = safe_parse_json(response.content, default_structure={
            "title": "Traffic Analysis Report",
            "summary": "Analysis in progress",
            "content": response.content if response.content else "No content generated",
            "key_insights": [],
            "recommendations": []
        })
        
        # Add metadata
        report["mode"] = "quick"
        report["region"] = region
        report["timestamp"] = time_range.get("end", "").strftime("%Y-%m-%d %H:%M") if time_range.get("end") else ""
        
        return report
        
    async def _generate_deep_report(
        self,
        query: str,
        research_data: Dict[str, Any],
        region: str
    ) -> Dict[str, Any]:
        """Generate deep mode report (comprehensive analysis)."""
        
        config = self.config.get("report_modes", {}).get("deep", {})
        sections = config.get("sections", [
            "Executive Summary",
            "Traffic Patterns Analysis",
            "Incident Analysis",
            "Weather Impact",
            "Contributing Factors",
            "Recommendations"
        ])
        
        synthesis = research_data.get("synthesis", {})
        sources = research_data.get("sources", {})
        time_range = research_data.get("time_range", {})
        
        prompt = f"""Generate a comprehensive deep analysis report with the following sections:
{json.dumps(sections, indent=2)}

Query: {query}
Region: {region}
Time Period: {time_range.get('description', 'Recent')}

Research Context:
{json.dumps(synthesis, indent=2)}

Data Sources:
- Events: {len(sources.get('database', {}).get('events', []))}
- Trips: {len(sources.get('database', {}).get('trips', []))}
- Weather: {len(sources.get('database', {}).get('weather', []))}
- Hotspots: {len(sources.get('hotspots', []))}
- Statistics: {len(sources.get('event_statistics', []))}

Write a 1500-3000 word comprehensive analysis that:
1. Provides executive summary with key findings
2. Analyzes traffic patterns with specific metrics
3. Details incident types, locations, and impacts
4. Correlates weather with traffic performance
5. Identifies contributing factors and anomalies
6. Offers actionable recommendations

Return JSON with:
{{
    "title": "Report title",
    "executive_summary": "2-3 paragraph summary",
    "sections": {{
        "section_name": "section content",
        ...
    }},
    "key_findings": ["finding 1", "finding 2", ...],
    "recommendations": ["rec 1", "rec 2", ...],
    "data_citations": ["citation 1", "citation 2", ...]
}}
"""

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        report = safe_parse_json(response.content, default_structure={
            "title": "Deep Traffic Analysis",
            "executive_summary": response.content[:500] if response.content else "Analysis in progress",
            "sections": {"Analysis": response.content if response.content else "No content generated"},
            "key_findings": [],
            "recommendations": []
        })
        
        # Add metadata
        report["mode"] = "deep"
        report["region"] = region
        report["timestamp"] = time_range.get("end", "").strftime("%Y-%m-%d %H:%M") if time_range.get("end") else ""
        
        return report
        
    async def _generate_pdf_analysis(
        self,
        query: str,
        research_data: Dict[str, Any],
        region: str
    ) -> Dict[str, Any]:
        """Generate PDF reader mode analysis."""
        
        # This would integrate with PDF parsing logic
        # For now, provide a structured response format
        
        prompt = f"""Analyze this query about traffic documents/data:

Query: {query}
Region: {region}

Provide a structured response that:
1. Directly answers the query
2. Cites specific data sources
3. Provides relevant context
4. Suggests follow-up questions

Return JSON with:
{{
    "title": "Response title",
    "answer": "Direct answer to query",
    "supporting_data": ["data point 1", "data point 2", ...],
    "citations": ["source 1", "source 2", ...],
    "follow_up_questions": ["question 1", "question 2", ...]
}}
"""

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        report = safe_parse_json(response.content, default_structure={
            "title": "Document Analysis",
            "answer": response.content if response.content else "Analysis in progress",
            "supporting_data": [],
            "citations": [],
            "follow_up_questions": []
        })
        
        report["mode"] = "pdf_reader"
        report["region"] = region
        
        return report

