"""Evaluator Agent - Assesses quality using RAGAS metrics."""

from typing import Dict, Any, List
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
import json

from .base import BaseAgent
from utils.logger import get_logger

logger = get_logger(__name__)


class EvaluatorAgent(BaseAgent):
    """
    Evaluator Agent assesses report quality using RAGAS-inspired metrics.
    
    Evaluates:
    - Context Precision: Relevance of retrieved data
    - Context Recall: Completeness of context
    - Faithfulness: Grounding in source data
    - Answer Relevancy: Alignment with query
    - Overall Quality: Comprehensive assessment
    """
    
    def __init__(self, llm: ChatOpenAI = None):
        """Initialize Evaluator Agent."""
        super().__init__(
            name="Evaluator Agent",
            role="QA and Metrics Scorer",
            llm=llm,
            temperature=0.1  # Very low temperature for consistent scoring
        )
        
    def get_system_prompt(self) -> str:
        """Get evaluator agent system prompt."""
        return """You are the Evaluator Agent for TRAFFIX, assessing report quality using rigorous metrics.

Evaluation Framework (RAGAS-inspired):

1. CONTEXT PRECISION (0-1): How relevant is the retrieved data to the query?
   - 1.0: All context directly relevant
   - 0.5: Mix of relevant and irrelevant
   - 0.0: Context not relevant

2. CONTEXT RECALL (0-1): How complete is the context for answering the query?
   - 1.0: All necessary information present
   - 0.5: Some gaps in information
   - 0.0: Critical information missing

3. FAITHFULNESS (0-1): Are all claims grounded in the source data?
   - 1.0: Every claim supported by data
   - 0.5: Some unsupported claims
   - 0.0: Claims contradict data

4. ANSWER RELEVANCY (0-1): Does the report address the original query?
   - 1.0: Directly answers query
   - 0.5: Partially addresses query
   - 0.0: Off-topic

5. CLARITY (0-1): Is the report clear and well-written?
   - 1.0: Excellent clarity
   - 0.5: Adequate clarity
   - 0.0: Confusing or poorly written

Provide numerical scores and detailed justifications for each metric.
"""
        
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate report quality.
        
        Args:
            state: Workflow state containing final_report, research_data, query
            
        Returns:
            Updated state with evaluation_metrics
        """
        query = state.get("query", "")
        report = state.get("final_report", state.get("edited_report", state.get("generated_report", {})))
        research_data = state.get("research_data", {})
        
        logger.info("Evaluator Agent assessing report quality")
        
        try:
            # Compute evaluation metrics
            metrics = await self._compute_metrics(query, report, research_data)
            
            state["evaluation_metrics"] = metrics
            state["next_agent"] = "complete"
            
            # Log summary
            overall_score = metrics.get("overall_score", 0)
            logger.info(f"Evaluation complete: Overall score = {overall_score:.2f}")
            
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            state["evaluation_metrics"] = {
                "error": str(e),
                "overall_score": 0.0
            }
            state["next_agent"] = "complete"
            
        return state
        
    async def _compute_metrics(
        self,
        query: str,
        report: Dict[str, Any],
        research_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compute RAGAS-inspired quality metrics."""
        
        # Extract report content
        report_content = self._extract_report_content(report)
        
        # Extract research context
        synthesis = research_data.get("synthesis", {})
        sources = research_data.get("sources", {})
        
        prompt = f"""Evaluate this traffic analysis report using the RAGAS framework:

ORIGINAL QUERY:
{query}

REPORT CONTENT:
{report_content}

RESEARCH CONTEXT:
{json.dumps(synthesis, indent=2)}

DATA SOURCES USED:
- Events: {len(sources.get('database', {}).get('events', []))}
- Trips: {len(sources.get('database', {}).get('trips', []))}
- Weather: {len(sources.get('database', {}).get('weather', []))}

Evaluate each metric (0.0 to 1.0 scale):

1. CONTEXT PRECISION: How relevant was the retrieved data?
2. CONTEXT RECALL: How complete was the data coverage?
3. FAITHFULNESS: Are claims grounded in data?
4. ANSWER RELEVANCY: Does report address the query?
5. CLARITY: Is the report well-written?

Return JSON:
{{
    "metrics": {{
        "context_precision": 0.0-1.0,
        "context_recall": 0.0-1.0,
        "faithfulness": 0.0-1.0,
        "answer_relevancy": 0.0-1.0,
        "clarity": 0.0-1.0
    }},
    "justifications": {{
        "context_precision": "explanation",
        "context_recall": "explanation",
        "faithfulness": "explanation",
        "answer_relevancy": "explanation",
        "clarity": "explanation"
    }},
    "overall_score": 0.0-1.0,
    "strengths": ["strength 1", "strength 2", ...],
    "weaknesses": ["weakness 1", "weakness 2", ...],
    "improvement_suggestions": ["suggestion 1", "suggestion 2", ...]
}}
"""

        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        evaluation = json.loads(response.content)
        
        # Calculate overall score if not provided
        if "overall_score" not in evaluation:
            metrics = evaluation.get("metrics", {})
            overall = sum(metrics.values()) / len(metrics) if metrics else 0.0
            evaluation["overall_score"] = round(overall, 2)
            
        return evaluation
        
    def _extract_report_content(self, report: Dict[str, Any]) -> str:
        """Extract readable content from report structure."""
        content_parts = []
        
        if "title" in report:
            content_parts.append(f"Title: {report['title']}")
            
        if "summary" in report:
            content_parts.append(f"\nSummary: {report['summary']}")
            
        if "content" in report:
            content_parts.append(f"\n{report['content']}")
            
        if "executive_summary" in report:
            content_parts.append(f"\nExecutive Summary: {report['executive_summary']}")
            
        if "sections" in report:
            for section_name, section_content in report["sections"].items():
                content_parts.append(f"\n## {section_name}\n{section_content}")
                
        if "key_insights" in report:
            insights = "\n- " + "\n- ".join(report["key_insights"])
            content_parts.append(f"\nKey Insights:{insights}")
            
        if "recommendations" in report:
            recs = "\n- " + "\n- ".join(report["recommendations"])
            content_parts.append(f"\nRecommendations:{recs}")
            
        return "\n".join(content_parts)

