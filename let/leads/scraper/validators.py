import ipaddress
import logging
import socket
from urllib.parse import urlparse

logger = logging.getLogger('leads.scraper')


class SSRFValidationError(Exception):
    pass


_CLOUD_METADATA_IPS = {
    ipaddress.IPv4Address('169.254.169.254'),
}

_PRIVATE_NETWORKS = [
    ipaddress.IPv4Network('10.0.0.0/8'),
    ipaddress.IPv4Network('172.16.0.0/12'),
    ipaddress.IPv4Network('192.168.0.0/16'),
    ipaddress.IPv4Network('127.0.0.0/8'),
    ipaddress.IPv6Network('::1/128'),
]


def validate_url(url: str) -> str:
    parsed = urlparse(url)

    if parsed.scheme not in ('http', 'https'):
        logger.warning('SSRF block: invalid scheme=%s url=%s', parsed.scheme, url)
        raise SSRFValidationError('Only HTTP and HTTPS URLs are allowed.')

    hostname = parsed.hostname
    if not hostname:
        logger.warning('SSRF block: missing hostname url=%s', url)
        raise SSRFValidationError('Invalid URL: missing hostname.')

    try:
        resolved_ip = socket.getaddrinfo(hostname, None)[0][4][0]
    except socket.gaierror:
        logger.warning('SSRF block: DNS resolution failed hostname=%s url=%s', hostname, url)
        raise SSRFValidationError(f'Could not resolve hostname: {hostname}')

    try:
        ip_obj = ipaddress.ip_address(resolved_ip)
    except ValueError:
        logger.warning('SSRF block: invalid resolved IP=%s url=%s', resolved_ip, url)
        raise SSRFValidationError(f'Invalid IP address resolved: {resolved_ip}')

    if ip_obj in _CLOUD_METADATA_IPS:
        logger.warning('SSRF block: cloud metadata endpoint ip=%s url=%s', ip_obj, url)
        raise SSRFValidationError('Requests to cloud metadata endpoints are not allowed.')

    for network in _PRIVATE_NETWORKS:
        if ip_obj in network:
            logger.warning('SSRF block: private/loopback ip=%s network=%s url=%s', ip_obj, network, url)
            raise SSRFValidationError('Requests to private or loopback IP addresses are not allowed.')

    logger.info('URL validated ok hostname=%s resolved_ip=%s', hostname, resolved_ip)
    return url
