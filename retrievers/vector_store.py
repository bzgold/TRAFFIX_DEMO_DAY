"""Vector store management for Qdrant."""

from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from langchain_openai import OpenAIEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
import os
import logging
from datetime import datetime
import uuid

from utils.config_loader import get_config

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """Manages vector storage and retrieval using Qdrant."""
    
    def __init__(
        self,
        collection_name: Optional[str] = None,
        qdrant_url: Optional[str] = None,
        qdrant_api_key: Optional[str] = None
    ):
        """Initialize vector store manager."""
        config = get_config()
        vector_config = config.get("vector_store", {})
        
        self.collection_name = collection_name or vector_config.get("collection_name", "traffix_context")
        
        # Initialize Qdrant client
        qdrant_url = qdrant_url or os.getenv("QDRANT_HOST", "localhost")
        qdrant_port = os.getenv("QDRANT_PORT", "6333")
        qdrant_api_key = qdrant_api_key or os.getenv("QDRANT_API_KEY")
        
        if qdrant_url == "localhost":
            self.client = QdrantClient(host=qdrant_url, port=int(qdrant_port))
        else:
            self.client = QdrantClient(url=f"https://{qdrant_url}", api_key=qdrant_api_key)
            
        # Initialize embeddings
        embeddings_config = config.get("embeddings", {})
        self.embeddings = OpenAIEmbeddings(
            model=embeddings_config.get("model", "text-embedding-3-small"),
            dimensions=embeddings_config.get("dimensions", 1536)
        )
        
        self.vector_size = embeddings_config.get("dimensions", 1536)
        self.distance = Distance.COSINE
        
        # Text splitter for chunking
        rag_config = config.get("rag", {})
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=rag_config.get("chunk_size", 600),
            chunk_overlap=rag_config.get("chunk_overlap", 100),
            length_function=len,
        )
        
        # Initialize collection
        self._ensure_collection()
        
        logger.info(f"Vector store initialized: {self.collection_name}")
        
    def _ensure_collection(self):
        """Ensure collection exists, create if not."""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]
            
            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size,
                        distance=self.distance
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")
        except Exception as e:
            logger.error(f"Error ensuring collection: {e}")
            
    async def add_documents(
        self,
        documents: List[str],
        metadata: Optional[List[Dict[str, Any]]] = None,
        doc_type: str = "general"
    ) -> List[str]:
        """
        Add documents to vector store.
        
        Args:
            documents: List of document texts
            metadata: Optional metadata for each document
            doc_type: Type of document (event, weather, trip, etc.)
            
        Returns:
            List of document IDs
        """
        if not documents:
            return []
            
        # Chunk documents
        chunks = []
        chunk_metadata = []
        
        for i, doc in enumerate(documents):
            doc_chunks = self.text_splitter.split_text(doc)
            doc_meta = metadata[i] if metadata and i < len(metadata) else {}
            
            for j, chunk in enumerate(doc_chunks):
                chunks.append(chunk)
                chunk_metadata.append({
                    **doc_meta,
                    "doc_type": doc_type,
                    "chunk_index": j,
                    "total_chunks": len(doc_chunks),
                    "timestamp": datetime.now().isoformat()
                })
                
        # Generate embeddings
        embeddings = await self.embeddings.aembed_documents(chunks)
        
        # Create points
        points = []
        doc_ids = []
        
        for i, (chunk, embedding, meta) in enumerate(zip(chunks, embeddings, chunk_metadata)):
            doc_id = str(uuid.uuid4())
            doc_ids.append(doc_id)
            
            point = PointStruct(
                id=doc_id,
                vector=embedding,
                payload={
                    "text": chunk,
                    **meta
                }
            )
            points.append(point)
            
        # Upload to Qdrant
        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )
        
        logger.info(f"Added {len(points)} chunks to vector store")
        
        return doc_ids
        
    async def search(
        self,
        query: str,
        top_k: int = 5,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents.
        
        Args:
            query: Query text
            top_k: Number of results to return
            filter_conditions: Optional filters (e.g., {"doc_type": "event"})
            
        Returns:
            List of matching documents with scores
        """
        # Generate query embedding
        query_embedding = await self.embeddings.aembed_query(query)
        
        # Build filter
        query_filter = None
        if filter_conditions:
            conditions = []
            for key, value in filter_conditions.items():
                conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )
            if conditions:
                query_filter = Filter(must=conditions)
                
        # Search
        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=top_k,
            query_filter=query_filter
        )
        
        # Format results
        documents = []
        for result in results:
            documents.append({
                "id": result.id,
                "text": result.payload.get("text", ""),
                "score": result.score,
                "metadata": {k: v for k, v in result.payload.items() if k != "text"}
            })
            
        logger.info(f"Retrieved {len(documents)} documents for query")
        
        return documents
        
    async def delete_documents(
        self,
        filter_conditions: Dict[str, Any]
    ) -> int:
        """
        Delete documents matching filter conditions.
        
        Args:
            filter_conditions: Filters for deletion
            
        Returns:
            Number of documents deleted
        """
        conditions = []
        for key, value in filter_conditions.items():
            conditions.append(
                FieldCondition(key=key, match=MatchValue(value=value))
            )
            
        if not conditions:
            logger.warning("No filter conditions provided for deletion")
            return 0
            
        query_filter = Filter(must=conditions)
        
        result = self.client.delete(
            collection_name=self.collection_name,
            points_selector=query_filter
        )
        
        logger.info(f"Deleted documents matching filter")
        
        return 1  # Qdrant doesn't return count

