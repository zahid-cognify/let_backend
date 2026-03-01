import uuid
from django.conf import settings
from django.db import models


class Lead(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='leads')
    url = models.URLField(max_length=2048)
    company_name = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    emails = models.JSONField(default=list)
    phones = models.JSONField(default=list)
    social_links = models.JSONField(default=dict)
    tech_stack = models.JSONField(default=list)
    scraped_at = models.DateTimeField(auto_now_add=True)
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', '-saved_at']),
        ]
        ordering = ['-saved_at']

    def __str__(self):
        return f'{self.company_name or self.url} ({self.user})'
