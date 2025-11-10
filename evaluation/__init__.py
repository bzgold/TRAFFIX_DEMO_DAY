"""Evaluation module for TRAFFIX using RAGAS metrics."""

from .ragas_eval import RAGASEvaluator, evaluate_report, create_test_dataset

__all__ = ["RAGASEvaluator", "evaluate_report", "create_test_dataset"]

