import ipaddress
import socket
from urllib.parse import urlparse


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
        raise SSRFValidationError('Only HTTP and HTTPS URLs are allowed.')

    hostname = parsed.hostname
    if not hostname:
        raise SSRFValidationError('Invalid URL: missing hostname.')

    try:
        resolved_ip = socket.getaddrinfo(hostname, None)[0][4][0]
    except socket.gaierror:
        raise SSRFValidationError(f'Could not resolve hostname: {hostname}')

    try:
        ip_obj = ipaddress.ip_address(resolved_ip)
    except ValueError:
        raise SSRFValidationError(f'Invalid IP address resolved: {resolved_ip}')

    if ip_obj in _CLOUD_METADATA_IPS:
        raise SSRFValidationError('Requests to cloud metadata endpoints are not allowed.')

    for network in _PRIVATE_NETWORKS:
        if ip_obj in network:
            raise SSRFValidationError('Requests to private or loopback IP addresses are not allowed.')

    return url
