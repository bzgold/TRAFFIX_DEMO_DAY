"""Naive retriever - basic vector similarity search."""

from typing import List, Dict, Any
import logging

from .vector_store import VectorStoreManager
from utils.config_loader import get_config

logger = logging.getLogger(__name__)


class NaiveRetriever:
    """
    Naive retrieval strategy using simple vector similarity.
    
    This is the baseline approach:
    - Embed query
    - Find top-k most similar vectors
    - Return documents
    """
    
    def __init__(self, vector_store: VectorStoreManager = None):
        """Initialize naive retriever."""
        self.vector_store = vector_store or VectorStoreManager()
        
        config = get_config()
        rag_config = config.get("rag", {})
        self.top_k = rag_config.get("top_k", 5)
        self.similarity_threshold = rag_config.get("similarity_threshold", 0.7)
        
        logger.info("Naive retriever initialized")
        
    async def retrieve(
        self,
        query: str,
        top_k: int = None,
        filter_conditions: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve documents using naive similarity search.
        
        Args:
            query: Query text
            top_k: Number of results (default from config)
            filter_conditions: Optional metadata filters
            
        Returns:
            List of retrieved documents with scores
        """
        top_k = top_k or self.top_k
        
        logger.info(f"Naive retrieval for query: {query[:100]}...")
        
        # Simple vector search
        results = await self.vector_store.search(
            query=query,
            top_k=top_k,
            filter_conditions=filter_conditions
        )
        
        # Filter by similarity threshold
        filtered_results = [
            r for r in results 
            if r["score"] >= self.similarity_threshold
        ]
        
        logger.info(f"Retrieved {len(filtered_results)} documents (threshold: {self.similarity_threshold})")
        
        return filtered_results
        
    def format_context(self, documents: List[Dict[str, Any]]) -> str:
        """Format retrieved documents as context string."""
        if not documents:
            return "No relevant context found."
            
        context_parts = []
        for i, doc in enumerate(documents, 1):
            context_parts.append(
                f"[Document {i}] (Score: {doc['score']:.3f})\n{doc['text']}\n"
            )
            
        return "\n".join(context_parts)

