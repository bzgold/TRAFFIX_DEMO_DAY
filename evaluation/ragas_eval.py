"""RAGAS evaluation for TRAFFIX reports."""

from typing import Dict, Any, List, Optional
from datasets import Dataset
import pandas as pd
import logging
from datetime import datetime
import json

from ragas import evaluate
from ragas.metrics import (
    context_precision,
    context_recall,
    faithfulness,
    answer_relevancy,
)
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from utils.config_loader import get_config
from utils.logger import get_logger

logger = get_logger(__name__)


class RAGASEvaluator:
    """
    RAGAS-based evaluator for TRAFFIX reports.
    
    Evaluates:
    - Context Precision: Relevance of retrieved context
    - Context Recall: Completeness of context
    - Faithfulness: Grounding in source data
    - Answer Relevancy: Alignment with query
    """
    
    def __init__(
        self,
        llm: Optional[ChatOpenAI] = None,
        embeddings: Optional[OpenAIEmbeddings] = None
    ):
        """Initialize RAGAS evaluator."""
        config = get_config()
        
        # Initialize LLM for evaluation
        if llm is None:
            llm_config = config.get("llm", {})
            self.llm = ChatOpenAI(
                model=llm_config.get("model", "gpt-4o"),
                temperature=0.1  # Low temperature for consistent evaluation
            )
        else:
            self.llm = llm
            
        # Initialize embeddings
        if embeddings is None:
            embeddings_config = config.get("embeddings", {})
            self.embeddings = OpenAIEmbeddings(
                model=embeddings_config.get("model", "text-embedding-3-small")
            )
        else:
            self.embeddings = embeddings
            
        # Load evaluation config
        self.eval_config = config.get("evaluation", {})
        
        # Define metrics
        self.metrics = [
            context_precision,
            context_recall,
            faithfulness,
            answer_relevancy,
        ]
        
        logger.info("RAGAS evaluator initialized")
        
    def evaluate_single(
        self,
        query: str,
        answer: str,
        contexts: List[str],
        ground_truth: Optional[str] = None
    ) -> Dict[str, float]:
        """
        Evaluate a single query-answer pair.
        
        Args:
            query: User query
            answer: Generated answer/report
            contexts: Retrieved context chunks
            ground_truth: Optional ground truth answer for comparison
            
        Returns:
            Dictionary of metric scores
        """
        # Create dataset
        data = {
            "question": [query],
            "answer": [answer],
            "contexts": [contexts],
        }
        
        if ground_truth:
            data["ground_truth"] = [ground_truth]
            
        dataset = Dataset.from_dict(data)
        
        # Run evaluation
        try:
            result = evaluate(
                dataset=dataset,
                metrics=self.metrics,
                llm=self.llm,
                embeddings=self.embeddings
            )
            
            scores = result.to_pandas().to_dict('records')[0]
            logger.info(f"Evaluation complete: {scores}")
            
            return scores
            
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            return {
                "context_precision": 0.0,
                "context_recall": 0.0,
                "faithfulness": 0.0,
                "answer_relevancy": 0.0,
                "error": str(e)
            }
            
    def evaluate_batch(
        self,
        test_cases: List[Dict[str, Any]]
    ) -> pd.DataFrame:
        """
        Evaluate multiple test cases.
        
        Args:
            test_cases: List of test case dictionaries with:
                - question: User query
                - answer: Generated answer
                - contexts: Retrieved contexts
                - ground_truth (optional): Expected answer
                
        Returns:
            DataFrame with evaluation results
        """
        # Prepare dataset
        data = {
            "question": [tc["question"] for tc in test_cases],
            "answer": [tc["answer"] for tc in test_cases],
            "contexts": [tc["contexts"] for tc in test_cases],
        }
        
        # Add ground truth if available
        if all("ground_truth" in tc for tc in test_cases):
            data["ground_truth"] = [tc["ground_truth"] for tc in test_cases]
            
        dataset = Dataset.from_dict(data)
        
        # Run evaluation
        try:
            result = evaluate(
                dataset=dataset,
                metrics=self.metrics,
                llm=self.llm,
                embeddings=self.embeddings
            )
            
            results_df = result.to_pandas()
            
            # Add metadata
            results_df["evaluation_timestamp"] = datetime.now().isoformat()
            
            logger.info(f"Batch evaluation complete: {len(test_cases)} cases")
            
            return results_df
            
        except Exception as e:
            logger.error(f"Batch evaluation failed: {e}")
            # Return empty DataFrame with error column
            return pd.DataFrame({
                "question": [tc["question"] for tc in test_cases],
                "error": [str(e)] * len(test_cases)
            })
            
    def evaluate_workflow_result(
        self,
        workflow_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Evaluate TRAFFIX workflow result.
        
        Args:
            workflow_result: Result from workflow.run()
            
        Returns:
            Evaluation metrics dictionary
        """
        # Extract components
        query = workflow_result.get("query", "")
        report = workflow_result.get("final_report") or workflow_result.get("generated_report", {})
        research_data = workflow_result.get("research_data", {})
        
        # Extract answer text
        answer = self._extract_answer_text(report)
        
        # Extract contexts
        contexts = self._extract_contexts(research_data)
        
        # Evaluate
        scores = self.evaluate_single(
            query=query,
            answer=answer,
            contexts=contexts
        )
        
        # Add workflow metadata
        scores["workflow_mode"] = workflow_result.get("mode", "unknown")
        scores["workflow_region"] = workflow_result.get("region", "unknown")
        scores["evaluation_timestamp"] = datetime.now().isoformat()
        
        return scores
        
    def _extract_answer_text(self, report: Dict[str, Any]) -> str:
        """Extract text from report structure."""
        if not report:
            return ""
            
        parts = []
        
        if "summary" in report:
            parts.append(report["summary"])
            
        if "content" in report:
            parts.append(report["content"])
            
        if "executive_summary" in report:
            parts.append(report["executive_summary"])
            
        if "sections" in report:
            for section_content in report["sections"].values():
                parts.append(section_content)
                
        return "\n\n".join(parts)
        
    def _extract_contexts(self, research_data: Dict[str, Any]) -> List[str]:
        """Extract context chunks from research data."""
        contexts = []
        
        # Add synthesis
        synthesis = research_data.get("synthesis", {})
        if synthesis:
            contexts.append(json.dumps(synthesis, indent=2))
            
        # Add data summaries
        sources = research_data.get("sources", {})
        if "database" in sources:
            db_meta = sources["database"].get("metadata", {})
            contexts.append(f"Database contains: {db_meta}")
            
        if "event_statistics" in sources:
            stats = sources["event_statistics"][:5]  # Top 5 stats
            contexts.append(f"Event statistics: {json.dumps(stats, indent=2)}")
            
        if "hotspots" in sources:
            hotspots = sources["hotspots"][:5]  # Top 5 hotspots
            contexts.append(f"Congestion hotspots: {json.dumps(hotspots, indent=2)}")
            
        if "tavily" in sources:
            tavily = sources["tavily"]
            contexts.append(f"External context: {tavily.get('answer', '')}")
            
        return contexts if contexts else ["No context available"]
        
    def save_results(
        self,
        results: pd.DataFrame,
        output_path: str
    ):
        """Save evaluation results to file."""
        try:
            results.to_csv(output_path, index=False)
            logger.info(f"Results saved to {output_path}")
        except Exception as e:
            logger.error(f"Failed to save results: {e}")


def evaluate_report(
    query: str,
    report: Dict[str, Any],
    research_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Convenience function to evaluate a single report.
    
    Args:
        query: User query
        report: Generated report
        research_data: Research data used
        
    Returns:
        Evaluation scores
    """
    evaluator = RAGASEvaluator()
    
    workflow_result = {
        "query": query,
        "final_report": report,
        "research_data": research_data
    }
    
    return evaluator.evaluate_workflow_result(workflow_result)


def create_test_dataset(
    test_cases: List[Dict[str, Any]],
    output_path: str
) -> Dataset:
    """
    Create and save a test dataset for evaluation.
    
    Args:
        test_cases: List of test case dictionaries
        output_path: Path to save dataset
        
    Returns:
        HuggingFace Dataset object
    """
    data = {
        "question": [tc["question"] for tc in test_cases],
        "contexts": [tc.get("contexts", []) for tc in test_cases],
    }
    
    if all("ground_truth" in tc for tc in test_cases):
        data["ground_truth"] = [tc["ground_truth"] for tc in test_cases]
        
    dataset = Dataset.from_dict(data)
    
    # Save dataset
    dataset.save_to_disk(output_path)
    logger.info(f"Test dataset saved to {output_path}")
    
    return dataset


# Example test cases
EXAMPLE_TEST_CASES = [
    {
        "question": "Why was traffic congested on I-395 yesterday evening?",
        "contexts": [
            "I-395 had 3 lane closures between 4-6 PM for road work",
            "Weather conditions: moderate rain, visibility reduced to 2 miles",
            "Traffic volume was 15% above normal for that time period"
        ],
        "ground_truth": "Traffic was congested due to lane closures for road work combined with moderate rain reducing visibility and speeds."
    },
    {
        "question": "What were the main causes of delays in Virginia last week?",
        "contexts": [
            "Virginia recorded 127 traffic incidents last week",
            "42% were crash-related, 30% were road work, 28% weather-related",
            "Average clearance time was 45 minutes"
        ],
        "ground_truth": "Main causes were crashes (42%), road construction (30%), and weather (28%), with average delays of 45 minutes."
    },
    {
        "question": "How did weather affect traffic reliability in DC?",
        "contexts": [
            "Heavy rain on Tuesday reduced network reliability by 18%",
            "Snow on Friday caused 25% drop in reliability",
            "Clear days averaged 92% reliability"
        ],
        "ground_truth": "Weather significantly impacted reliability: heavy rain reduced it by 18%, snow by 25%, while clear days maintained 92% reliability."
    }
]


if __name__ == "__main__":
    # Example usage
    evaluator = RAGASEvaluator()
    
    # Evaluate example test cases
    results = evaluator.evaluate_batch(EXAMPLE_TEST_CASES)
    
    print("Evaluation Results:")
    print(results)
    
    # Save results
    evaluator.save_results(results, "evaluation_results.csv")

