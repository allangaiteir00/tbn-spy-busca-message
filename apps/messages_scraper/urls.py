from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.messages_scraper.views import MessageViewSet, ProviderViewSet

router = DefaultRouter()
router.register(r'messages', MessageViewSet, basename='message')
router.register(r'providers', ProviderViewSet, basename='provider')

urlpatterns = [
    path('', include(router.urls)),
]
