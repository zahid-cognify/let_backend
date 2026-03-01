from rest_framework import status
from rest_framework.generics import ListCreateAPIView, RetrieveAPIView
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import Lead
from .scraper.scraper import ScraperError, scrape_url
from .serializers import LeadSerializer, ScrapeRequestSerializer


class ScrapeView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'scrape'

    def post(self, request):
        serializer = ScrapeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        url = serializer.validated_data['url']
        try:
            data = scrape_url(url)
        except ScraperError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(data, status=status.HTTP_200_OK)


class LeadListCreateView(ListCreateAPIView):
    serializer_class = LeadSerializer

    def get_queryset(self):
        return Lead.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class LeadRetrieveView(RetrieveAPIView):
    serializer_class = LeadSerializer

    def get_queryset(self):
        return Lead.objects.filter(user=self.request.user)
