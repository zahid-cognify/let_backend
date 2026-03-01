from django.urls import path

from .views import LeadListCreateView, LeadRetrieveView, ScrapeView

urlpatterns = [
    path('scrape/', ScrapeView.as_view(), name='lead-scrape'),
    path('', LeadListCreateView.as_view(), name='lead-list-create'),
    path('<uuid:pk>/', LeadRetrieveView.as_view(), name='lead-retrieve'),
]
