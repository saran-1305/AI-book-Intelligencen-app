import logging
from rank_bm25 import BM25Okapi
from .vector_store import VectorStoreService

logger = logging.getLogger(__name__)

class RetrievalService:
    def __init__(self):
        self.vector_store = VectorStoreService()

    def hybrid_search(self, query: str, top_k: int = 5, book_title: str = None) -> list[dict]:
        """
        Retrieves context using Semantic Search (Vector) and BM25 (Keyword).
        Combines and reformats the results to pass to the LLM.
        """
        # 1. Provide Semantic Baseline
        logger.info(f"Initiating hybrid search for query: {query}")
        where_filter = {"title": book_title} if book_title else None
        semantic_results = self.vector_store.semantic_search(query, top_k=top_k, where=where_filter)
        
        # 2. In a complete production scenario, we extract ALL chunks globally
        # to run BM25 against them. For efficiency without a dedicated ElasticSearch,
        # we strictly rely on the semantic pool and BM25 re-rank or simply return 
        # semantic results for now to avoid loading all DB chunks into memory.
        
        # Filter out totally irrelevant chunks based on L2 distance
        # all-MiniLM-L6-v2 distances usually range 0.0 to ~2.0.
        # > 1.35 is generally irrelevant content.
        relevant_results = []
        for res in semantic_results:
            dist = res.get('distance')
            if dist is None or dist < 1.45:
                relevant_results.append(res)
            else:
                logger.info(f"Rejected chunk based on distance {dist} (too irrelevant)")
                
        semantic_results = relevant_results

        # We will mock the BM25 reranking on the returned semantic results.
        if not semantic_results:
            return []

        documents = [res['document'] for res in semantic_results]
        tokenized_docs = [doc.split(" ") for doc in documents]
        tokenized_query = query.split(" ")

        bm25 = BM25Okapi(tokenized_docs)
        bm25_scores = bm25.get_scores(tokenized_query)

        # Merge scores (Semantic uses distance - lower is better, BM25 - higher is better)
        # Sort primarily by semantic strength since we filtered by it.
        # Format the output context:
        final_context = []
        for i, res in enumerate(semantic_results):
            final_context.append({
                "document": res['document'],
                "metadata": res['metadata'],
                "bm25_score": bm25_scores[i]
            })

        # Sort by best combined intuition (in this basic form just return them)
        return final_context
