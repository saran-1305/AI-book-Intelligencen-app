from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from apps.books.models import Book
from apps.books.serializers import BookSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status

class BookViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Standard CRUD API for Books.
    Note: Real RAG based search happens in the RAG app. 
    This provides basic standard listings and filtering.
    """
    queryset = Book.objects.all().prefetch_related('authors', 'genres')
    serializer_class = BookSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['authors__name', 'genres__name']
    search_fields = ['title', 'description', 'authors__name']
    ordering_fields = ['rating', 'publication_date', 'created_at']
    ordering = ['-rating']

    def _summary_prompt(self, title, context):
        return f"""
You are a professional book summarizer.

Book: {title}

Context:
{context}

Write a 4 sentence summary:
- Sentence 1: overall story
- Sentence 2: main character + setting
- Sentence 3: conflict
- Sentence 4: theme

Do not repeat phrases.
Do not be generic.
Write naturally.
"""

    def _genre_prompt(self, title, context):
        return f"""
You are a literary classifier.

Book: {title}

Context:
{context}

Task:
- Identify the primary genre
- Suggest 2 sub-genres

Return format:
Primary Genre: <genre>
Sub Genres: <genre1>, <genre2>
"""

    def _recommendation_prompt(self, title, context):
        return f"""
You are a book recommendation engine.

Book: {title}

Context:
{context}

Suggest 3 similar books.

For each:
- Book name
- One-line reason why it's similar

Keep it concise and specific.
"""

    def _generate_insight(self, insight_type, title, context):
        import logging
        from django.core.cache import cache
        from apps.rag.services.generation import GenerationService
        logger = logging.getLogger(__name__)

        if insight_type == "summary":
            prompt = self._summary_prompt(title, context)
        elif insight_type == "genre":
            prompt = self._genre_prompt(title, context)
        elif insight_type == "recommendations":
            prompt = self._recommendation_prompt(title, context)
        else:
            raise ValueError(f"Unsupported insight type: {insight_type}")

        cache_key = f"insight_openrouter_v1_{insight_type}_{hash(title + context)}"
        cached_val = cache.get(cache_key)
        if cached_val:
            logger.info(f"[Cache Hit] Returning cached {insight_type} insight.")
            return {"answer": cached_val, "result": cached_val, "mode": "cache"}

        generator = GenerationService()
        result = generator.query_openrouter(prompt=prompt, temperature=0.7)
        cache.set(cache_key, result, timeout=3600)
        return {"answer": result, "result": result, "mode": "ai"}

    @action(detail=True, methods=['get'])
    def summary(self, request, pk=None):
        book = self.get_object()
        try:
            res = self._generate_insight("summary", book.title, book.description or "")
        except Exception as exc:
            return Response({"error": f"AI service unavailable: {str(exc)}"}, status=500)
        return Response(res)

    @action(detail=True, methods=['get'])
    def genre(self, request, pk=None):
        book = self.get_object()
        try:
            res = self._generate_insight("genre", book.title, book.description or "")
        except Exception as exc:
            return Response({"error": f"AI service unavailable: {str(exc)}"}, status=500)
        return Response(res)

    @action(detail=True, methods=['get'])
    def recommendations(self, request, pk=None):
        book = self.get_object()
        try:
            res = self._generate_insight("recommendations", book.title, book.description or "")
        except Exception as exc:
            return Response({"error": f"AI service unavailable: {str(exc)}"}, status=500)
        return Response(res)

    @action(detail=False, methods=['post'], url_path='generate-insight')
    def generate_insight(self, request):
        insight_type = request.data.get("type")
        title = request.data.get("title", "")
        context = request.data.get("context", "")

        if insight_type not in {"summary", "genre", "recommendations"}:
            return Response({"error": "Invalid insight type"}, status=status.HTTP_400_BAD_REQUEST)
        if not title:
            return Response({"error": "Book title is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            res = self._generate_insight(insight_type, title, context)
        except Exception as exc:
            return Response({"error": f"AI service unavailable: {str(exc)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response(res, status=status.HTTP_200_OK)
