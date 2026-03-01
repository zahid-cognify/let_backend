from rest_framework import serializers

from .models import Lead


class LeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = [
            'id', 'user', 'url', 'company_name', 'description',
            'emails', 'phones', 'social_links', 'tech_stack',
            'scraped_at', 'saved_at',
        ]
        read_only_fields = ['id', 'user', 'scraped_at', 'saved_at']


class ScrapeRequestSerializer(serializers.Serializer):
    url = serializers.URLField(max_length=2048)
