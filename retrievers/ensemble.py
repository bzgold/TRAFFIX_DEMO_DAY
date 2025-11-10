"""Ensemble retriever - combines multiple retrieval strategies."""

from typing import List, Dict, Any
import logging

from .vector_store import VectorStoreManager
from .naive import NaiveRetriever
from .bm25 import BM25Retriever
from .multi_query import MultiQueryRetriever
from utils.config_loader import get_config

logger = logging.getLogger(__name__)


class EnsembleRetriever:
    """
    Ensemble retrieval strategy combining multiple approaches.
    
    Combines:
    - Naive vector search (semantic similarity)
    - BM25 (keyword matching)
    - Multi-Query (query expansion)
    
    Uses weighted voting to produce final ranking.
    """
    
    def __init__(
        self,
        vector_store: VectorStoreManager = None,
        weights: Dict[str, float] = None
    ):
        """
        Initialize ensemble retriever.
        
        Args:
            vector_store: Shared vector store instance
            weights: Dictionary of retriever weights
                     {"naive": 0.3, "bm25": 0.3, "multi_query": 0.4}
        """
        self.vector_store = vector_store or VectorStoreManager()
        
        # Initialize individual retrievers
        self.naive = NaiveRetriever(self.vector_store)
        self.bm25 = BM25Retriever(self.vector_store)
        self.multi_query = MultiQueryRetriever(self.vector_store)
        
        # Set weights
        config = get_config()
        default_weights = config.get("rag", {}).get("retriever_weights", {
            "naive": 0.3,
            "bm25": 0.3,
            "multi_query": 0.4
        })
        self.weights = weights or default_weights
        
        # Normalize weights
        total_weight = sum(self.weights.values())
        self.weights = {k: v / total_weight for k, v in self.weights.items()}
        
        logger.info(f"Ensemble retriever initialized with weights: {self.weights}")
        
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter_conditions: Dict[str, Any] = None,
        use_retrievers: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve documents using ensemble approach.
        
        Args:
            query: Query text
            top_k: Number of final results
            filter_conditions: Optional metadata filters
            use_retrievers: List of retrievers to use (default: all)
            
        Returns:
            List of documents with ensemble scores
        """
        logger.info(f"Ensemble retrieval for: {query[:100]}...")
        
        # Determine which retrievers to use
        if use_retrievers is None:
            use_retrievers = ["naive", "bm25", "multi_query"]
            
        # Retrieve from each strategy
        retriever_results = {}
        
        if "naive" in use_retrievers:
            try:
                results = await self.naive.retrieve(
                    query=query,
                    top_k=top_k * 2,  # Get more candidates
                    filter_conditions=filter_conditions
                )
                retriever_results["naive"] = results
                logger.info(f"Naive retriever: {len(results)} results")
            except Exception as e:
                logger.error(f"Naive retrieval failed: {e}")
                retriever_results["naive"] = []
                
        if "bm25" in use_retrievers:
            try:
                results = await self.bm25.retrieve(
                    query=query,
                    top_k=top_k * 2,
                    filter_conditions=filter_conditions
                )
                retriever_results["bm25"] = results
                logger.info(f"BM25 retriever: {len(results)} results")
            except Exception as e:
                logger.error(f"BM25 retrieval failed: {e}")
                retriever_results["bm25"] = []
                
        if "multi_query" in use_retrievers:
            try:
                results = await self.multi_query.retrieve(
                    query=query,
                    top_k=top_k * 2,
                    filter_conditions=filter_conditions
                )
                retriever_results["multi_query"] = results
                logger.info(f"Multi-Query retriever: {len(results)} results")
            except Exception as e:
                logger.error(f"Multi-Query retrieval failed: {e}")
                retriever_results["multi_query"] = []
                
        # Combine and rank results
        ensemble_results = self._combine_results(retriever_results, top_k)
        
        logger.info(f"Ensemble retrieval complete: {len(ensemble_results)} final results")
        
        return ensemble_results
        
    def _combine_results(
        self,
        retriever_results: Dict[str, List[Dict[str, Any]]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        Combine results from multiple retrievers using weighted voting.
        
        Ensemble scoring:
        final_score = sum(weight_i * normalized_score_i)
        """
        # Normalize scores within each retriever
        normalized_results = {}
        
        for retriever_name, results in retriever_results.items():
            if not results:
                normalized_results[retriever_name] = []
                continue
                
            # Get score range
            scores = [r["score"] for r in results]
            min_score = min(scores) if scores else 0
            max_score = max(scores) if scores else 1
            score_range = max_score - min_score if max_score > min_score else 1
            
            # Normalize to [0, 1]
            normalized = []
            for r in results:
                doc = r.copy()
                doc["normalized_score"] = (r["score"] - min_score) / score_range
                normalized.append(doc)
                
            normalized_results[retriever_name] = normalized
            
        # Aggregate scores by document ID
        doc_scores = {}  # doc_id -> {doc, weighted_score, retrievers}
        
        for retriever_name, results in normalized_results.items():
            weight = self.weights.get(retriever_name, 0)
            
            for doc in results:
                doc_id = doc["id"]
                
                if doc_id not in doc_scores:
                    doc_scores[doc_id] = {
                        "doc": doc,
                        "weighted_score": 0,
                        "retrievers": []
                    }
                    
                doc_scores[doc_id]["weighted_score"] += doc["normalized_score"] * weight
                doc_scores[doc_id]["retrievers"].append(retriever_name)
                
        # Boost documents found by multiple retrievers
        for doc_id, data in doc_scores.items():
            num_retrievers = len(data["retrievers"])
            if num_retrievers > 1:
                # Boost by 10% for each additional retriever
                boost = 1 + (0.1 * (num_retrievers - 1))
                data["weighted_score"] *= boost
                
        # Sort by weighted score
        ranked = sorted(
            doc_scores.values(),
            key=lambda x: x["weighted_score"],
            reverse=True
        )
        
        # Format final results
        final_results = []
        for item in ranked[:top_k]:
            doc = item["doc"].copy()
            doc["ensemble_score"] = item["weighted_score"]
            doc["metadata"]["retrievers_used"] = item["retrievers"]
            doc["metadata"]["num_retrievers"] = len(item["retrievers"])
            final_results.append(doc)
            
        return final_results
        
    async def set_bm25_index(self, documents: List[Dict[str, Any]]):
        """Convenience method to index documents for BM25."""
        await self.bm25.index_documents(documents)

