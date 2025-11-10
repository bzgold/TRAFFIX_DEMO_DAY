"""Multi-Query retriever - generates multiple query variations."""

from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import json
import logging

from .vector_store import VectorStoreManager
from utils.config_loader import get_config

logger = logging.getLogger(__name__)


class MultiQueryRetriever:
    """
    Multi-Query retrieval strategy.
    
    Approach:
    1. Generate multiple query variations using LLM
    2. Retrieve documents for each variation
    3. Merge and deduplicate results
    4. Re-rank by frequency and score
    
    Benefits:
    - Overcomes query phrasing limitations
    - Captures different aspects of question
    - Improves recall
    """
    
    def __init__(
        self,
        vector_store: VectorStoreManager = None,
        llm: ChatOpenAI = None
    ):
        """Initialize multi-query retriever."""
        self.vector_store = vector_store or VectorStoreManager()
        
        # Initialize LLM for query generation
        if llm is None:
            config = get_config()
            llm_config = config.get("llm", {})
            self.llm = ChatOpenAI(
                model=llm_config.get("model", "gpt-4o"),
                temperature=0.7,
                max_tokens=500
            )
        else:
            self.llm = llm
            
        logger.info("Multi-Query retriever initialized")
        
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        num_queries: int = 3,
        filter_conditions: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve documents using multi-query approach.
        
        Args:
            query: Original query text
            top_k: Number of results per query variation
            num_queries: Number of query variations to generate
            filter_conditions: Optional metadata filters
            
        Returns:
            List of retrieved documents with aggregated scores
        """
        logger.info(f"Multi-Query retrieval for: {query[:100]}...")
        
        # Generate query variations
        query_variations = await self._generate_query_variations(query, num_queries)
        query_variations.insert(0, query)  # Include original query
        
        logger.info(f"Generated {len(query_variations)} query variations")
        
        # Retrieve for each variation
        all_results = {}  # doc_id -> {doc, scores, count}
        
        for q in query_variations:
            results = await self.vector_store.search(
                query=q,
                top_k=top_k,
                filter_conditions=filter_conditions
            )
            
            for doc in results:
                doc_id = doc["id"]
                if doc_id not in all_results:
                    all_results[doc_id] = {
                        "doc": doc,
                        "scores": [],
                        "count": 0
                    }
                all_results[doc_id]["scores"].append(doc["score"])
                all_results[doc_id]["count"] += 1
                
        # Aggregate and rank results
        ranked_results = self._rank_results(all_results, len(query_variations))
        
        # Return top-k overall
        final_results = ranked_results[:top_k]
        
        logger.info(f"Retrieved {len(final_results)} documents after multi-query aggregation")
        
        return final_results
        
    async def _generate_query_variations(
        self,
        query: str,
        num_queries: int
    ) -> List[str]:
        """Generate query variations using LLM."""
        
        system_prompt = """You are a query expansion expert for traffic analysis.
Generate alternative phrasings of the user's query that capture different aspects or perspectives.

Guidelines:
- Maintain the core intent
- Vary terminology and focus
- Consider different angles (causes, impacts, locations, times)
- Keep queries concise and specific
"""

        user_prompt = f"""Generate {num_queries} alternative versions of this traffic analysis query:

Original Query: {query}

Return ONLY a JSON array of alternative queries, no explanations:
["query 1", "query 2", "query 3"]
"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            variations = json.loads(response.content)
            
            if isinstance(variations, list):
                return variations[:num_queries]
            else:
                logger.warning("LLM returned non-list response for query variations")
                return []
                
        except Exception as e:
            logger.error(f"Query variation generation failed: {e}")
            # Fallback: simple keyword variations
            return [
                query,
                f"What caused {query}",
                f"Traffic patterns related to {query}"
            ][:num_queries]
            
    def _rank_results(
        self,
        results_dict: Dict[str, Dict],
        num_queries: int
    ) -> List[Dict[str, Any]]:
        """
        Rank results based on frequency and score.
        
        Ranking formula:
        score = (avg_similarity * 0.7) + (frequency_ratio * 0.3)
        """
        ranked = []
        
        for doc_id, data in results_dict.items():
            avg_score = sum(data["scores"]) / len(data["scores"])
            frequency_ratio = data["count"] / num_queries
            
            # Combined score
            final_score = (avg_score * 0.7) + (frequency_ratio * 0.3)
            
            doc = data["doc"].copy()
            doc["score"] = final_score
            doc["metadata"]["query_frequency"] = data["count"]
            doc["metadata"]["avg_similarity"] = avg_score
            
            ranked.append(doc)
            
        # Sort by final score
        ranked.sort(key=lambda x: x["score"], reverse=True)
        
        return ranked

