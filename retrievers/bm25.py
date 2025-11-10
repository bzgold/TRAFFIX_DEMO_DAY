"""BM25 retriever - keyword-based search."""

from typing import List, Dict, Any
from rank_bm25 import BM25Okapi
import logging

from .vector_store import VectorStoreManager

logger = logging.getLogger(__name__)


class BM25Retriever:
    """
    BM25 retrieval strategy using keyword matching.
    
    Benefits:
    - Good for exact keyword matches
    - Complements semantic search
    - Fast and efficient
    """
    
    def __init__(self, vector_store: VectorStoreManager = None):
        """Initialize BM25 retriever."""
        self.vector_store = vector_store or VectorStoreManager()
        self.bm25 = None
        self.documents = []
        self.document_ids = []
        
        logger.info("BM25 retriever initialized")
        
    async def index_documents(self, documents: List[Dict[str, Any]]):
        """
        Index documents for BM25 search.
        
        Args:
            documents: List of documents with 'text' and 'id' fields
        """
        self.documents = documents
        self.document_ids = [doc.get("id", i) for i, doc in enumerate(documents)]
        
        # Tokenize documents (simple whitespace tokenization)
        tokenized_docs = [
            doc["text"].lower().split() 
            for doc in documents
        ]
        
        # Create BM25 index
        self.bm25 = BM25Okapi(tokenized_docs)
        
        logger.info(f"Indexed {len(documents)} documents for BM25")
        
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter_conditions: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve documents using BM25 ranking.
        
        Args:
            query: Query text
            top_k: Number of results
            filter_conditions: Optional metadata filters
            
        Returns:
            List of retrieved documents with BM25 scores
        """
        if self.bm25 is None:
            # If not indexed, fetch all documents and index
            all_docs = await self._fetch_all_documents()
            await self.index_documents(all_docs)
            
        logger.info(f"BM25 retrieval for query: {query[:100]}...")
        
        # Tokenize query
        query_tokens = query.lower().split()
        
        # Get BM25 scores
        scores = self.bm25.get_scores(query_tokens)
        
        # Get top-k indices
        top_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )[:top_k]
        
        # Format results
        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # Only include non-zero scores
                doc = self.documents[idx].copy()
                doc["score"] = float(scores[idx])
                results.append(doc)
                
        # Apply filters if provided
        if filter_conditions:
            results = self._apply_filters(results, filter_conditions)
            
        logger.info(f"Retrieved {len(results)} documents with BM25")
        
        return results
        
    async def _fetch_all_documents(self) -> List[Dict[str, Any]]:
        """Fetch all documents from vector store for indexing."""
        # This is a simplified approach
        # In production, you'd want to maintain a separate index
        try:
            # Search with a generic query to get documents
            docs = await self.vector_store.search(
                query="traffic congestion analysis",
                top_k=1000  # Fetch many documents
            )
            return docs
        except Exception as e:
            logger.error(f"Failed to fetch documents: {e}")
            return []
            
    def _apply_filters(
        self,
        documents: List[Dict[str, Any]],
        filter_conditions: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Apply metadata filters to results."""
        filtered = []
        for doc in documents:
            metadata = doc.get("metadata", {})
            if all(metadata.get(k) == v for k, v in filter_conditions.items()):
                filtered.append(doc)
        return filtered

