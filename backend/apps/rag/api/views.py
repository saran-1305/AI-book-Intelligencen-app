from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import time
import logging
import threading
from django.core.cache import cache

from apps.rag.services.retrieval import RetrievalService
from apps.rag.services.generation import GenerationService
from apps.rag.services.ingestion import trigger_background_ingestion

logger = logging.getLogger(__name__)

class RAGQueryAPIView(APIView):
    def post(self, request, *args, **kwargs):
        """
        Receives { "question": "..." }
        Returns AI generated answer + context citations.
        """
        question = request.data.get('question')
        if not question:
            # Fallback to query just in case the frontend still sends query
            question = request.data.get('query')
            
        book_title = request.data.get('book_title')
        
        if not question:
            logger.error("[Step 1] No question provided in request.")
            return Response({"error": "Question is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        logger.info(f"[Step 1] Received question: {question} for book: {book_title}")
        start_time = time.time()
        
        # 1. Retrieve Context
        logger.info("[Step 2] Retrieving context chunks from Vector Store...")
        retriever = RetrievalService()
        
        # If the frontend prepended [Context: Book 1], clean it for semantic search to improve accuracy
        clean_question = question
        if "[Context: Book" in question:
            clean_question = question.split("]", 1)[-1].strip()
            
        try:
            # Task 5: Check Cache
            cache_key = f"rag_answer_{book_title}_{clean_question}".replace(" ", "_")
            cached_response = cache.get(cache_key)
            if cached_response:
                logger.info("[Cache] Returning cached answer.")
                return Response(cached_response)

            context_chunks = retriever.hybrid_search(clean_question, top_k=3, book_title=book_title)
            
            generator = GenerationService()
            
            # FEATURE 1: SMART FALLBACK LOGIC
            if context_chunks:
                logger.info(f"[Step 3] Retrieved {len(context_chunks)} chunks for context.")
                response_data = generator.generate_answer(clean_question, context_chunks)
                
                final_response = {
                    "answer": response_data["answer"],
                    "mode": "rag",
                    "sources": response_data["citations"],
                    "status": "success"
                }
            else:
                logger.info("[Step 3] No chunks found! Firing Fallback Logic & Background Fetch.")
                ingest_query = book_title if book_title else clean_question
                threading.Thread(target=trigger_background_ingestion, args=(ingest_query,)).start()
                
                fallback_answer = generator.query_llm(
                    system_prompt=f"You are an expert AI. No specific textbooks found. The user is asking about the book '{book_title}'. Use general knowledge to answer clearly and concisely.",
                    user_prompt=clean_question
                )
                
                final_response = {
                    "answer": fallback_answer,
                    "mode": "fallback", # Task 2 format
                    "note": "Learning from web for better answers next time",
                    "sources": [],
                    "status": "success"
                }
            
            # Store in cache for 1 hour
            cache.set(cache_key, final_response, timeout=3600)
            
            return Response(final_response)
        
        except Exception as e:
            logger.error(f"[Error] RAG Pipeline Exception: {str(e)}")
            return Response({
                "answer": "I'm having trouble processing your request right now. Please try again later.",
                "mode": "error",
                "sources": []
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
