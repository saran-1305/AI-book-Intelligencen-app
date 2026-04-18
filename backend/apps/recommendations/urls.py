from django.urls import path
from apps.recommendations.api.views import RecommendationsAPIView

urlpatterns = [
    path('book/<str:pk>/', RecommendationsAPIView.as_view(), name='book-recommendations'),
]
