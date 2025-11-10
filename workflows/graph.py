"""LangGraph workflow definition for TRAFFIX multi-agent system."""

from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
import logging
from datetime import datetime

from .state import WorkflowState, create_initial_state
from agents import (
    SupervisorAgent,
    ResearchAgent,
    WriterAgent,
    EditorAgent,
    EvaluatorAgent
)
from data.db_connection import initialize_database, close_database
from utils.logger import get_logger

logger = get_logger(__name__)


class TrafficAnalysisWorkflow:
    """
    LangGraph workflow for traffic analysis.
    
    Orchestrates multi-agent collaboration:
    1. Supervisor: Routes task
    2. Research: Gathers data
    3. Writer: Creates narrative
    4. Editor: Refines quality
    5. Evaluator: Assesses metrics
    """
    
    def __init__(self):
        """Initialize workflow and agents."""
        logger.info("Initializing TRAFFIX workflow")
        
        # Initialize agents
        self.supervisor = SupervisorAgent()
        self.research = ResearchAgent()
        self.writer = WriterAgent()
        self.editor = EditorAgent()
        self.evaluator = EvaluatorAgent()
        
        # Build graph
        self.graph = self._build_graph()
        self.app = self.graph.compile(checkpointer=MemorySaver())
        
        logger.info("TRAFFIX workflow initialized")
        
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state graph."""
        
        # Create graph
        workflow = StateGraph(WorkflowState)
        
        # Add nodes (agents)
        workflow.add_node("supervisor", self._supervisor_node)
        workflow.add_node("research", self._research_node)
        workflow.add_node("writer", self._writer_node)
        workflow.add_node("editor", self._editor_node)
        workflow.add_node("evaluator", self._evaluator_node)
        
        # Set entry point
        workflow.set_entry_point("supervisor")
        
        # Add conditional edges based on next_agent
        workflow.add_conditional_edges(
            "supervisor",
            self._route_from_supervisor,
            {
                "research": "research",
                "complete": END
            }
        )
        
        workflow.add_conditional_edges(
            "research",
            self._route_from_research,
            {
                "writer": "writer",
                "complete": END
            }
        )
        
        workflow.add_conditional_edges(
            "writer",
            self._route_from_writer,
            {
                "editor": "editor",
                "evaluator": "evaluator",
                "complete": END
            }
        )
        
        workflow.add_conditional_edges(
            "editor",
            self._route_from_editor,
            {
                "evaluator": "evaluator",
                "complete": END
            }
        )
        
        workflow.add_conditional_edges(
            "evaluator",
            lambda state: "complete",
            {
                "complete": END
            }
        )
        
        return workflow
        
    async def _supervisor_node(self, state: WorkflowState) -> WorkflowState:
        """Execute Supervisor Agent."""
        logger.info("Executing Supervisor Agent")
        
        try:
            state = await self.supervisor.process(state)
            state["execution_log"].append({
                "agent": "supervisor",
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            })
        except Exception as e:
            logger.error(f"Supervisor failed: {e}")
            state["errors"].append(f"Supervisor: {str(e)}")
            state["next_agent"] = "complete"
            
        return state
        
    async def _research_node(self, state: WorkflowState) -> WorkflowState:
        """Execute Research Agent."""
        logger.info("Executing Research Agent")
        
        try:
            state = await self.research.process(state)
            state["execution_log"].append({
                "agent": "research",
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            })
        except Exception as e:
            logger.error(f"Research failed: {e}")
            state["errors"].append(f"Research: {str(e)}")
            state["next_agent"] = "complete"
            
        return state
        
    async def _writer_node(self, state: WorkflowState) -> WorkflowState:
        """Execute Writer Agent."""
        logger.info("Executing Writer Agent")
        
        try:
            state = await self.writer.process(state)
            state["execution_log"].append({
                "agent": "writer",
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            })
        except Exception as e:
            logger.error(f"Writer failed: {e}")
            state["errors"].append(f"Writer: {str(e)}")
            state["next_agent"] = "complete"
            
        return state
        
    async def _editor_node(self, state: WorkflowState) -> WorkflowState:
        """Execute Editor Agent."""
        logger.info("Executing Editor Agent")
        
        try:
            state = await self.editor.process(state)
            state["execution_log"].append({
                "agent": "editor",
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            })
        except Exception as e:
            logger.error(f"Editor failed: {e}")
            state["errors"].append(f"Editor: {str(e)}")
            state["next_agent"] = "complete"
            # Use unedited report
            state["final_report"] = state.get("generated_report")
            
        return state
        
    async def _evaluator_node(self, state: WorkflowState) -> WorkflowState:
        """Execute Evaluator Agent."""
        logger.info("Executing Evaluator Agent")
        
        try:
            state = await self.evaluator.process(state)
            state["execution_log"].append({
                "agent": "evaluator",
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            })
        except Exception as e:
            logger.error(f"Evaluator failed: {e}")
            state["errors"].append(f"Evaluator: {str(e)}")
            state["next_agent"] = "complete"
            
        return state
        
    def _route_from_supervisor(self, state: WorkflowState) -> Literal["research", "complete"]:
        """Route from Supervisor."""
        next_agent = state.get("next_agent", "complete")
        return "research" if next_agent == "research" else "complete"
        
    def _route_from_research(self, state: WorkflowState) -> Literal["writer", "complete"]:
        """Route from Research."""
        next_agent = state.get("next_agent", "complete")
        return "writer" if next_agent == "writer" else "complete"
        
    def _route_from_writer(self, state: WorkflowState) -> Literal["editor", "evaluator", "complete"]:
        """Route from Writer."""
        next_agent = state.get("next_agent", "complete")
        if next_agent == "editor":
            return "editor"
        elif next_agent == "evaluator":
            return "evaluator"
        else:
            return "complete"
            
    def _route_from_editor(self, state: WorkflowState) -> Literal["evaluator", "complete"]:
        """Route from Editor."""
        next_agent = state.get("next_agent", "complete")
        return "evaluator" if next_agent == "evaluator" else "complete"
        
    async def run(
        self,
        query: str,
        mode: str = "quick",
        region: str = "Virginia",
        time_range: Dict[str, datetime] = None
    ) -> Dict[str, Any]:
        """
        Run the workflow.
        
        Args:
            query: User query
            mode: Report mode (quick, deep, pdf_reader)
            region: Region to analyze
            time_range: Optional time range
            
        Returns:
            Final state with report and metrics
        """
        logger.info(f"Running workflow: mode={mode}, region={region}")
        
        # Ensure database is initialized
        await initialize_database()
        
        # Create initial state
        initial_state = create_initial_state(
            query=query,
            mode=mode,
            region=region,
            time_range=time_range
        )
        
        # Run workflow
        config = {"configurable": {"thread_id": "traffix_session"}}
        
        try:
            final_state = await self.app.ainvoke(initial_state, config)
            logger.info("Workflow completed successfully")
            return final_state
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            return {
                **initial_state,
                "errors": [str(e)],
                "final_report": {
                    "title": "Error",
                    "content": f"Workflow failed: {str(e)}",
                    "error": True
                }
            }


def create_workflow() -> TrafficAnalysisWorkflow:
    """
    Create and return a new workflow instance.
    
    Returns:
        Configured TrafficAnalysisWorkflow
    """
    return TrafficAnalysisWorkflow()


# Example usage
async def example_usage():
    """Example of how to use the workflow."""
    workflow = create_workflow()
    
    result = await workflow.run(
        query="Why was traffic worse on I-395 yesterday evening?",
        mode="quick",
        region="Virginia"
    )
    
    # Access results
    report = result.get("final_report", {})
    print(f"Title: {report.get('title')}")
    print(f"Content: {report.get('content')}")
    
    # Check metrics if available
    metrics = result.get("evaluation_metrics", {})
    if metrics:
        print(f"Quality Score: {metrics.get('overall_score')}")

