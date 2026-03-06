                          # cap at 80 chars
from django.http import HttpResponse
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.messages_scraper.models import MessageIndex, ScraperProvider
from apps.messages_scraper.serializers import MessageIndexSerializer
from apps.messages_scraper.services import (
    ScrapeIndexService,
    ScrapeContentService,
    ExportService,
    HoliricIntegrationService,
)
import json
import re

def _slugify(text: str) -> str:
    """Convert a title to a filename-safe slug, e.g. 'A Grande Mensagem' → 'a-grande-mensagem'"""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)   # remove special chars
    text = re.sub(r'[\s_]+', '-', text)     # spaces/underscores → hyphens
    text = re.sub(r'-+', '-', text)          # collapse multiple hyphens
    return text[:80]

class ProviderViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ScraperProvider.objects.filter(is_active=True)
    serializer_class = None  # will add serializer below

    def list(self, request):
        qs = self.get_queryset()
        data = list(qs.values('id', 'name', 'base_url', 'scraper_class', 'is_active'))
        return Response(data)


class MessageViewSet(viewsets.ModelViewSet):
    queryset = MessageIndex.objects.select_related('provider').all()
    serializer_class = MessageIndexSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['titulo', 'data_pregacao']
    ordering_fields = ['created_at', 'titulo', 'data_pregacao']
    ordering = ['-created_at']

    @action(detail=False, methods=['post'], url_path='scrape-index')
    def scrape_index(self, request):
        provider_id = request.data.get('provider_id')
        try:
            provider = ScraperProvider.objects.get(id=provider_id, is_active=True)
        except ScraperProvider.DoesNotExist:
            return Response({'error': 'Provider not found or inactive'}, status=status.HTTP_400_BAD_REQUEST)

        count = ScrapeIndexService().execute(provider)
        return Response({'provider': provider.name, 'new_messages': count})

    @action(detail=False, methods=['post'], url_path='scrape-content')
    def scrape_content(self, request):
        provider_id = request.data.get('provider_id')
        limit = request.data.get('limit')
        try:
            provider = ScraperProvider.objects.get(id=provider_id, is_active=True)
        except ScraperProvider.DoesNotExist:
            return Response({'error': 'Provider not found or inactive'}, status=status.HTTP_400_BAD_REQUEST)

        if limit:
            try:
                limit = int(limit)
            except ValueError:
                return Response({'error': 'Invalid limit'}, status=status.HTTP_400_BAD_REQUEST)

        count = ScrapeContentService().execute(provider, limit=limit)
        return Response({'provider': provider.name, 'processed_messages': count})

    @action(detail=False, methods=['get'], url_path='download/json')
    def download_json(self, request):
        provider_id = request.query_params.get('provider_id')
        content = ExportService().to_json_bytes(provider_id=provider_id)
        response = HttpResponse(content, content_type='application/json')
        response['Content-Disposition'] = 'attachment; filename="messages.json"'
        return response

    @action(detail=False, methods=['get'], url_path='download/txt')
    def download_txt_zip(self, request):
        provider_id = request.query_params.get('provider_id')
        max_words = int(request.query_params.get('words', 120))
        content = ExportService().to_txt_zip_bytes(provider_id=provider_id, max_words=max_words)
        response = HttpResponse(content, content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename="messages_txt.zip"'
        return response

    @action(detail=True, methods=['get'], url_path='download/json')
    def download_single_json(self, request, pk=None):
        message = self.get_object()
        content = ExportService().to_single_json_bytes(message)
        slug = _slugify(message.titulo)
        response = HttpResponse(content, content_type='application/json')
        response['Content-Disposition'] = f'attachment; filename="msg-{slug}.json"'
        return response

    @action(detail=True, methods=['get'], url_path='download/txt')
    def download_single_txt(self, request, pk=None):
        message = self.get_object()
        max_words = int(request.query_params.get('words', 120))
        content = ExportService().to_single_txt_bytes(message, max_words=max_words)
        slug = _slugify(message.titulo)
        response = HttpResponse(content, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="msg-{slug}.txt"'
        return response

    @action(detail=False, methods=['post'], url_path='sync-holiric')
    def sync_holiric(self, request):
        from django.conf import settings
        api_url = getattr(settings, 'HOLIRIC_API_URL', None)
        api_key = getattr(settings, 'HOLIRIC_API_KEY', None)

        if not api_url or not api_key:
            return Response(
                {'error': 'HOLIRIC_API_URL and HOLIRIC_API_KEY must be set in settings.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        provider_id = request.data.get('provider_id')
        max_words = int(request.data.get('words', 120))
        result = HoliricIntegrationService(api_url, api_key, max_words).sync(provider_id)
        return Response(result)
