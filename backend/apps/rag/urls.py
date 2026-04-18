from django.urls import path
from apps.rag.api.views import RAGQueryAPIView

urlpatterns = [
    path('query/', RAGQueryAPIView.as_view(), name='rag-query'),
]
