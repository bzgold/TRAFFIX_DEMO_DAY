"""State definition for LangGraph workflow."""

from typing import Dict, Any, List, Optional, TypedDict, Annotated
from datetime import datetime
import operator


class WorkflowState(TypedDict):
    """
    State schema for TRAFFIX workflow.
    
    This state is passed between agents and accumulates information.
    """
    # Input
    query: str  # User query
    mode: Optional[str]  # quick, deep, or pdf_reader
    region: Optional[str]  # District of Columbia or Virginia
    time_range: Optional[Dict[str, datetime]]  # Start and end times
    
    # Routing
    next_agent: str  # Next agent to execute
    agents_required: List[str]  # Sequence of agents
    priority: str  # high, medium, low
    supervisor_reasoning: str  # Supervisor's routing logic
    
    # Research Phase
    research_data: Optional[Dict[str, Any]]  # Gathered data from Research Agent
    
    # Writing Phase
    generated_report: Optional[Dict[str, Any]]  # Initial report from Writer
    
    # Editing Phase
    edited_report: Optional[Dict[str, Any]]  # Refined report from Editor
    edit_notes: Annotated[List[str], operator.add]  # Editor's change notes
    
    # Evaluation Phase
    evaluation_metrics: Optional[Dict[str, Any]]  # Quality metrics from Evaluator
    
    # Final Output
    final_report: Optional[Dict[str, Any]]  # Final report to return
    
    # Metadata
    execution_log: Annotated[List[Dict[str, Any]], operator.add]  # Execution trace
    errors: Annotated[List[str], operator.add]  # Error messages
    timestamp: datetime  # Workflow start time


def create_initial_state(
    query: str,
    mode: str = "quick",
    region: str = "Virginia",
    time_range: Optional[Dict[str, datetime]] = None
) -> WorkflowState:
    """
    Create initial workflow state.
    
    Args:
        query: User query
        mode: Report mode (quick, deep, pdf_reader)
        region: Region to analyze
        time_range: Optional time range
        
    Returns:
        Initial state dictionary
    """
    return WorkflowState(
        # Input
        query=query,
        mode=mode,
        region=region,
        time_range=time_range,
        
        # Routing
        next_agent="supervisor",
        agents_required=[],
        priority="medium",
        supervisor_reasoning="",
        
        # Agent outputs
        research_data=None,
        generated_report=None,
        edited_report=None,
        edit_notes=[],
        evaluation_metrics=None,
        final_report=None,
        
        # Metadata
        execution_log=[],
        errors=[],
        timestamp=datetime.now()
    )

