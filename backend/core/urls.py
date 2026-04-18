from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse


def api_root(request):
    return JsonResponse(
        {
            "status": "ok",
            "message": "AuraDocs backend is running.",
            "endpoints": {
                "books": "/api/books/",
                "rag": "/api/rag/",
                "recommendations": "/api/recommendations/",
            },
        }
    )

urlpatterns = [
    path('', api_root),
    path('admin/', admin.site.urls),
    path('api/books/', include('apps.books.urls')),
    path('api/rag/', include('apps.rag.urls')),
    path('api/recommendations/', include('apps.recommendations.urls')),
]
