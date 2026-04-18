from rest_framework.views import APIView
from rest_framework.response import Response
from apps.rag.services.vector_store import VectorStoreService

class RecommendationsAPIView(APIView):
    def get(self, request, pk, *args, **kwargs):
        """
        Uses chroma vector store to find similar books based on the input book ID.
        This provides a mock comparison until fully hooked to the book description embedding.
        """
        # In a real pipeline, we fetch the book's embedding from Chroma or generated it live.
        # We will do a generic semantic search related to a concept.
        store = VectorStoreService()
        
        # We mock the book's core concept since we don't have a direct embedding lookup
        # by book ID implemented in our simple mock chroma.
        results = store.semantic_search(f"Similar to book id {pk}", top_k=3)
        
        return Response({
            "message": "AI Based Recommendations",
            "recommended_chunks": results
        })
