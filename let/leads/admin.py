from django.contrib import admin

from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'url', 'user', 'saved_at')
    list_filter = ('user',)
    search_fields = ('company_name', 'url', 'user__email')
    readonly_fields = ('id', 'scraped_at', 'saved_at')
