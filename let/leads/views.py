import logging

from rest_framework import status
from rest_framework.generics import ListCreateAPIView, RetrieveAPIView
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import Lead
from .scraper.scraper import ScraperError, scrape_url
from .serializers import LeadSerializer, ScrapeRequestSerializer

logger = logging.getLogger('leads')


def _ip(request):
    return request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', '-'))


class ScrapeView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'scrape'

    def post(self, request):
        serializer = ScrapeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(
                'Scrape request invalid user=%s ip=%s errors=%s',
                request.user.email,
                _ip(request),
                serializer.errors,
            )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        url = serializer.validated_data['url']
        logger.info('Scrape started user=%s url=%s ip=%s', request.user.email, url, _ip(request))

        try:
            data = scrape_url(url)
        except ScraperError as exc:
            logger.warning(
                'Scrape failed user=%s url=%s reason=%s ip=%s',
                request.user.email,
                url,
                exc,
                _ip(request),
            )
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        logger.info(
            'Scrape completed user=%s url=%s emails=%d phones=%d tech=%s ip=%s',
            request.user.email,
            url,
            len(data.get('emails', [])),
            len(data.get('phones', [])),
            data.get('tech_stack', []),
            _ip(request),
        )
        return Response(data, status=status.HTTP_200_OK)


class LeadListCreateView(ListCreateAPIView):
    serializer_class = LeadSerializer

    def get_queryset(self):
        return Lead.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        lead = serializer.save(user=self.request.user)
        logger.info(
            'Lead saved user=%s lead_id=%s url=%s ip=%s',
            self.request.user.email,
            lead.id,
            lead.url,
            _ip(self.request),
        )

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        count = len(response.data) if isinstance(response.data, list) else response.data.get('count', '?')
        logger.info('Lead list fetched user=%s count=%s ip=%s', request.user.email, count, _ip(request))
        return response


class LeadRetrieveView(RetrieveAPIView):
    serializer_class = LeadSerializer

    def get_queryset(self):
        return Lead.objects.filter(user=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        logger.info(
            'Lead retrieved user=%s lead_id=%s ip=%s',
            request.user.email,
            kwargs.get('pk'),
            _ip(request),
        )
        return response
