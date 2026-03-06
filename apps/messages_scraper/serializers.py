from rest_framework import serializers
from apps.messages_scraper.models import MessageIndex, MessageParagraph, ScraperProvider


class ScraperProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScraperProvider
        fields = ['id', 'name', 'base_url', 'scraper_class', 'is_active', 'created_at']


class MessageParagraphSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageParagraph
        fields = ['id', 'paragrafo_ordem', 'texto']


class MessageIndexSerializer(serializers.ModelSerializer):
    provider_name = serializers.CharField(source='provider.name', read_only=True)
    paragraph_count = serializers.SerializerMethodField()

    class Meta:
        model = MessageIndex
        fields = [
            'id', 'provider', 'provider_name', 'url', 'titulo',
            'data_pregacao', 'link_upload', 'mapeado', 'processado',
            'created_at', 'paragraph_count',
        ]

    def get_paragraph_count(self, obj):
        return obj.paragraphs.count()


class MessageIndexDetailSerializer(MessageIndexSerializer):
    paragraphs = MessageParagraphSerializer(many=True, read_only=True)

    class Meta(MessageIndexSerializer.Meta):
        fields = MessageIndexSerializer.Meta.fields + ['paragraphs']
