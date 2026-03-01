import logging
import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from .validators import SSRFValidationError, validate_url

logger = logging.getLogger('leads.scraper')

MAX_RESPONSE_SIZE = 5 * 1024 * 1024  # 5 MB

EMAIL_REGEX = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')
PHONE_REGEX = re.compile(
    r'(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{1,4}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,4}(?:[-.\s]?\d{1,4})?'
)

SOCIAL_DOMAINS = {
    'linkedin': 'linkedin.com',
    'twitter': ('twitter.com', 'x.com'),
    'facebook': 'facebook.com',
    'instagram': 'instagram.com',
    'github': 'github.com',
}

TECH_SCRIPT_PATTERNS = {
    'react': re.compile(r'react(?:\.min)?\.js', re.I),
    'vue': re.compile(r'vue(?:\.min)?\.js', re.I),
    'angular': re.compile(r'angular(?:\.min)?\.js', re.I),
    'jquery': re.compile(r'jquery(?:\.min)?\.js', re.I),
    'wordpress': re.compile(r'/wp-content/', re.I),
    'shopify': re.compile(r'cdn\.shopify\.com', re.I),
    'wix': re.compile(r'static\.wixstatic\.com', re.I),
    'squarespace': re.compile(r'squarespace\.com', re.I),
}


class ScraperError(Exception):
    pass


def _detect_social(href: str) -> tuple[str, str] | None:
    for platform, domain in SOCIAL_DOMAINS.items():
        domains = domain if isinstance(domain, tuple) else (domain,)
        if any(d in href for d in domains):
            return platform, href
    return None


def _detect_tech_from_scripts(soup: BeautifulSoup) -> list[str]:
    found = set()
    for script in soup.find_all('script', src=True):
        src = script['src']
        for tech, pattern in TECH_SCRIPT_PATTERNS.items():
            if pattern.search(src):
                found.add(tech)
    return list(found)


def scrape_url(url: str) -> dict:
    logger.info('Validating URL: %s', url)
    try:
        validated_url = validate_url(url)
    except SSRFValidationError as exc:
        logger.warning('SSRF validation rejected url=%s reason=%s', url, exc)
        raise ScraperError(str(exc)) from exc

    logger.info('Fetching url=%s', validated_url)
    try:
        response = requests.get(
            validated_url,
            timeout=10,
            stream=True,
            headers={'User-Agent': 'LETBot/1.0'},
        )
        response.raise_for_status()

        content = b''
        truncated = False
        for chunk in response.iter_content(chunk_size=8192):
            content += chunk
            if len(content) > MAX_RESPONSE_SIZE:
                truncated = True
                break

        if truncated:
            logger.warning('Response truncated at 5 MB for url=%s', validated_url)
        else:
            logger.info('Fetched %d bytes from url=%s status=%s', len(content), validated_url, response.status_code)

    except requests.RequestException as exc:
        logger.error('Fetch failed url=%s error=%s', validated_url, exc)
        raise ScraperError(f'Failed to fetch URL: {exc}') from exc

    soup = BeautifulSoup(content, 'lxml')

    # company_name
    company_name = ''
    if soup.title and soup.title.string:
        company_name = soup.title.string.strip()
    if not company_name:
        og_site = soup.find('meta', property='og:site_name')
        if og_site:
            company_name = og_site.get('content', '').strip()
    if not company_name:
        h1 = soup.find('h1')
        if h1:
            company_name = h1.get_text(strip=True)

    # description
    description = ''
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    if meta_desc:
        description = meta_desc.get('content', '').strip()
    if not description:
        og_desc = soup.find('meta', property='og:description')
        if og_desc:
            description = og_desc.get('content', '').strip()

    # emails
    emails = set()
    for mailto in soup.find_all('a', href=re.compile(r'^mailto:', re.I)):
        address = mailto['href'][7:].split('?')[0].strip()
        if EMAIL_REGEX.match(address):
            emails.add(address)
    page_text = soup.get_text()
    for match in EMAIL_REGEX.findall(page_text):
        emails.add(match)
    emails = list(emails)[:10]

    # phones
    phones = set()
    for tel in soup.find_all('a', href=re.compile(r'^tel:', re.I)):
        number = tel['href'][4:].strip()
        phones.add(number)
    for match in PHONE_REGEX.findall(page_text):
        cleaned = match.strip()
        if len(re.sub(r'\D', '', cleaned)) >= 7:
            phones.add(cleaned)
    phones = list(phones)[:5]

    # social_links
    social_links: dict[str, str] = {}
    for anchor in soup.find_all('a', href=True):
        href = anchor['href']
        result = _detect_social(href)
        if result:
            platform, link = result
            if platform not in social_links:
                social_links[platform] = link

    # tech_stack
    tech_stack = set()
    powered_by = response.headers.get('X-Powered-By', '')
    if powered_by:
        tech_stack.add(powered_by)
    generator = soup.find('meta', attrs={'name': 'generator'})
    if generator:
        tech_stack.add(generator.get('content', '').strip())
    tech_stack.update(_detect_tech_from_scripts(soup))
    tech_stack.discard('')

    logger.info(
        'Parse complete url=%s company=%r emails=%d phones=%d socials=%s tech=%s',
        validated_url,
        company_name,
        len(emails),
        len(phones),
        list(social_links.keys()),
        list(tech_stack),
    )

    return {
        'url': url,
        'company_name': company_name,
        'description': description,
        'emails': emails,
        'phones': phones,
        'social_links': social_links,
        'tech_stack': list(tech_stack),
    }
