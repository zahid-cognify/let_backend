import logging

from rest_framework import status
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import LoginSerializer, RegisterSerializer

logger = logging.getLogger('accounts')


def _ip(request):
    return request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', '-'))


class RegisterView(CreateAPIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            logger.warning(
                'Registration failed: validation errors %s ip=%s',
                serializer.errors,
                _ip(request),
            )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        email = serializer.validated_data.get('email', '')
        logger.info('User registered: %s ip=%s', email, _ip(request))
        return Response({'detail': 'Registration successful.'}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            email = request.data.get('email', '<unknown>')
            logger.warning('Login failed for %s ip=%s errors=%s', email, _ip(request), serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        email = request.data.get('email', '<unknown>')
        logger.info('User logged in: %s ip=%s', email, _ip(request))
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            logger.warning(
                'Logout attempt without refresh token user=%s ip=%s',
                request.user.email,
                _ip(request),
            )
            return Response({'detail': 'Refresh token is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            logger.warning(
                'Logout with invalid/expired token user=%s ip=%s',
                request.user.email,
                _ip(request),
            )
            return Response({'detail': 'Invalid or expired token.'}, status=status.HTTP_400_BAD_REQUEST)
        logger.info('User logged out: %s ip=%s', request.user.email, _ip(request))
        return Response({'detail': 'Logout successful.'}, status=status.HTTP_200_OK)
