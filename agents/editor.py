"""Editor Agent - Reviews and refines generated reports."""

from typing import Dict, Any
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json

from .base import BaseAgent
from utils.logger import get_logger

logger = get_logger(__name__)


class EditorAgent(BaseAgent):
    """
    Editor Agent ensures report quality and consistency.
    
    Checks for:
    - Factual accuracy
    - Clarity and readability
    - Tone consistency
    - Proper citations
    - Grammar and style
    """
    
    def __init__(self, llm: ChatOpenAI = None):
        """Initialize Editor Agent."""
        super().__init__(
            name="Editor Agent",
            role="Quality Checker and Refiner",
            llm=llm,
            temperature=0.3
        )
        
    def get_system_prompt(self) -> str:
        """Get editor agent system prompt."""
        return """You are the Editor Agent for TRAFFIX, ensuring report quality and accuracy.

Your responsibilities:
1. Verify factual accuracy against research data
2. Improve clarity and readability
3. Ensure consistent professional tone
4. Check for proper data citations
5. Fix grammar, spelling, and formatting issues
6. Remove redundancy and improve flow

Quality Standards:
- All claims must be supported by research data
- Language should be clear and jargon-free
- Tone should be professional but accessible
- Numbers and statistics must be accurate
- Recommendations must be actionable and specific

Editing Approach:
- Preserve the writer's narrative voice
- Strengthen weak arguments with data
- Flag unsupported claims
- Suggest improvements, not rewrites
- Focus on high-impact changes
"""
        
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Review and refine generated report.
        
        Args:
            state: Workflow state containing generated_report and research_data
            
        Returns:
            Updated state with edited_report and edit_notes
        """
        report = state.get("generated_report", {})
        research_data = state.get("research_data", {})
        mode = state.get("mode", "quick")
        
        logger.info(f"Editor Agent reviewing {mode} report")
        
        try:
            # Perform editorial review
            edited_report, edit_notes = await self._review_report(report, research_data)
            
            state["edited_report"] = edited_report
            state["edit_notes"] = edit_notes
            state["final_report"] = edited_report  # Use edited version as final
            state["next_agent"] = "evaluator"
            
            logger.info(f"Editorial review complete: {len(edit_notes)} changes suggested")
            
        except Exception as e:
            logger.error(f"Editorial review failed: {e}")
            # Fall back to original report
            state["edited_report"] = report
            state["edit_notes"] = [f"Editorial review failed: {str(e)}"]
            state["final_report"] = report
            state["next_agent"] = "complete"
            
        return state
        
    async def _review_report(
        self,
        report: Dict[str, Any],
        research_data: Dict[str, Any]
    ) -> tuple[Dict[str, Any], list]:
        """Review report and return edited version with notes."""
        
        # Extract report content
        title = report.get("title", "")
        content = report.get("content", "")
        if not content and "executive_summary" in report:
            # For deep reports, concatenate sections
            content = report.get("executive_summary", "")
            sections = report.get("sections", {})
            for section_name, section_content in sections.items():
                content += f"\n\n## {section_name}\n{section_content}"
                
        # Prepare research summary for fact-checking
        synthesis = research_data.get("synthesis", {})
        metadata = research_data.get("sources", {}).get("database", {}).get("metadata", {})
        
        prompt = f"""Review this traffic analysis report for quality and accuracy:

ORIGINAL REPORT:
Title: {title}

{content}

RESEARCH DATA FOR VERIFICATION:
{json.dumps(synthesis, indent=2)}

Data Counts:
- Events: {metadata.get('event_count', 0)}
- Trips: {metadata.get('trip_records', 0)}
- Weather: {metadata.get('weather_records', 0)}

Review Checklist:
1. Factual Accuracy: Are all claims supported by the research data?
2. Clarity: Is the writing clear and easy to understand?
3. Flow: Does the narrative flow logically?
4. Citations: Are data points properly attributed?
5. Tone: Is it professional yet accessible?
6. Grammar: Any errors or awkward phrasing?

Provide:
1. Edited version of the report (improved but preserving voice)
2. List of changes made and reasons

Return JSON:
{{
    "edited_report": {{
        "title": "edited title",
        "content": "edited content",
        "key_insights": [...],
        "recommendations": [...]
    }},
    "edit_notes": [
        "Change 1: reason",
        "Change 2: reason",
        ...
    ],
    "quality_score": 0-100,
    "issues_found": ["issue 1", "issue 2", ...]
}}
"""

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        result = json.loads(response.content)
        
        edited_report = result.get("edited_report", report)
        edit_notes = result.get("edit_notes", [])
        
        # Add quality metadata
        edited_report["quality_score"] = result.get("quality_score", 85)
        edited_report["issues_found"] = result.get("issues_found", [])
        edited_report["editor_reviewed"] = True
        
        return edited_report, edit_notes

