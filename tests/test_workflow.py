"""Test cases for TRAFFIX workflow."""

import pytest
import asyncio
from datetime import datetime, timedelta

from workflows.graph import create_workflow
from workflows.state import create_initial_state


class TestWorkflow:
    """Test TRAFFIX workflow functionality."""
    
    @pytest.fixture
    def workflow(self):
        """Create workflow instance for testing."""
        return create_workflow()
        
    @pytest.mark.asyncio
    async def test_quick_mode_workflow(self, workflow):
        """Test quick mode report generation."""
        query = "Why was traffic congested on I-395 yesterday?"
        
        result = await workflow.run(
            query=query,
            mode="quick",
            region="Virginia"
        )
        
        # Check result structure
        assert "final_report" in result or "generated_report" in result
        assert "query" in result
        assert result["query"] == query
        assert result["mode"] == "quick"
        assert result["region"] == "Virginia"
        
        # Check report content
        report = result.get("final_report") or result.get("generated_report")
        assert report is not None
        assert "title" in report or "content" in report
        
    @pytest.mark.asyncio
    async def test_deep_mode_workflow(self, workflow):
        """Test deep mode report generation."""
        query = "Analyze I-395 congestion patterns for the past week"
        
        result = await workflow.run(
            query=query,
            mode="deep",
            region="Virginia"
        )
        
        # Check result structure
        assert "final_report" in result or "edited_report" in result
        assert result["mode"] == "deep"
        
        # Deep mode should include evaluation metrics
        if "evaluation_metrics" in result:
            metrics = result["evaluation_metrics"]
            assert "overall_score" in metrics or "metrics" in metrics
            
    @pytest.mark.asyncio
    async def test_dc_region(self, workflow):
        """Test workflow with District of Columbia region."""
        query = "What caused delays in DC today?"
        
        result = await workflow.run(
            query=query,
            mode="quick",
            region="District of Columbia"
        )
        
        assert result["region"] == "District of Columbia"
        
    def test_initial_state_creation(self):
        """Test initial state creation."""
        query = "Test query"
        state = create_initial_state(query, mode="quick", region="Virginia")
        
        assert state["query"] == query
        assert state["mode"] == "quick"
        assert state["region"] == "Virginia"
        assert state["next_agent"] == "supervisor"
        assert isinstance(state["execution_log"], list)
        assert isinstance(state["errors"], list)


class TestAgents:
    """Test individual agents."""
    
    @pytest.mark.asyncio
    async def test_supervisor_routing(self):
        """Test supervisor agent routing logic."""
        from agents import SupervisorAgent
        
        supervisor = SupervisorAgent()
        state = create_initial_state(
            "Why was traffic bad yesterday?",
            mode="quick",
            region="Virginia"
        )
        
        result = await supervisor.process(state)
        
        assert "next_agent" in result
        assert "mode" in result
        assert "region" in result
        
    @pytest.mark.asyncio
    async def test_research_agent(self):
        """Test research agent data gathering."""
        from agents import ResearchAgent
        
        research = ResearchAgent()
        state = create_initial_state(
            "Analyze traffic patterns",
            mode="quick",
            region="Virginia"
        )
        
        result = await research.process(state)
        
        assert "research_data" in result
        research_data = result["research_data"]
        assert "sources" in research_data or "synthesis" in research_data


class TestRetrievers:
    """Test retrieval strategies."""
    
    @pytest.mark.asyncio
    async def test_naive_retriever(self):
        """Test naive retrieval strategy."""
        from retrievers import NaiveRetriever, VectorStoreManager
        
        vector_store = VectorStoreManager()
        retriever = NaiveRetriever(vector_store)
        
        # Test retrieval (may return empty if no data indexed)
        results = await retriever.retrieve(
            query="traffic congestion",
            top_k=5
        )
        
        assert isinstance(results, list)
        
    @pytest.mark.asyncio
    async def test_ensemble_retriever(self):
        """Test ensemble retrieval strategy."""
        from retrievers import EnsembleRetriever, VectorStoreManager
        
        vector_store = VectorStoreManager()
        retriever = EnsembleRetriever(vector_store)
        
        results = await retriever.retrieve(
            query="traffic patterns",
            top_k=5
        )
        
        assert isinstance(results, list)


class TestDatabase:
    """Test database connections and queries."""
    
    @pytest.mark.asyncio
    async def test_database_connection(self):
        """Test database connection."""
        from data.db_connection import get_db_connection, initialize_database
        
        await initialize_database()
        db = get_db_connection()
        
        assert db is not None
        assert db.pool is not None
        
    @pytest.mark.asyncio
    async def test_event_queries(self):
        """Test event queries."""
        from data.queries import TrafficQueries
        from data.db_connection import initialize_database
        
        await initialize_database()
        queries = TrafficQueries()
        
        # Test getting events
        start_time = datetime.now() - timedelta(days=1)
        end_time = datetime.now()
        
        events = await queries.get_events_by_region(
            region="Virginia",
            start_time=start_time,
            end_time=end_time,
            limit=10
        )
        
        assert isinstance(events, list)
        
    @pytest.mark.asyncio
    async def test_trip_queries(self):
        """Test trip queries."""
        from data.queries import TrafficQueries
        from data.db_connection import initialize_database
        
        await initialize_database()
        queries = TrafficQueries()
        
        date = datetime.now()
        trips = await queries.get_hourly_metrics(
            region="Virginia",
            date=date
        )
        
        assert isinstance(trips, list)


class TestEvaluation:
    """Test RAGAS evaluation."""
    
    def test_ragas_evaluator_creation(self):
        """Test creating RAGAS evaluator."""
        from evaluation import RAGASEvaluator
        
        evaluator = RAGASEvaluator()
        
        assert evaluator is not None
        assert evaluator.llm is not None
        assert evaluator.embeddings is not None
        assert len(evaluator.metrics) > 0
        
    def test_evaluate_report(self):
        """Test report evaluation."""
        from evaluation import evaluate_report
        
        query = "Why was traffic bad?"
        report = {
            "title": "Traffic Analysis",
            "content": "Traffic was congested due to rain and road work.",
            "key_insights": ["Heavy rain reduced speeds", "Road work on I-395"]
        }
        research_data = {
            "synthesis": {
                "summary": "Rain and construction caused delays",
                "key_findings": ["Moderate rain", "2 lanes closed"]
            },
            "sources": {}
        }
        
        # Note: This requires API keys to run
        # scores = evaluate_report(query, report, research_data)
        # assert "faithfulness" in scores or "error" in scores


# Pytest configuration
pytest_plugins = ['pytest_asyncio']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

