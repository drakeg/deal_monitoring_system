"""Direct HTTPS retrieval; no proxies, redirects, credentials or access bypass."""
import http.client
import ipaddress
import os
import socket
import ssl
from urllib.parse import urlsplit

MAX_BYTES = 500_000

class CollectionError(ValueError):
    pass

def approved_category(url):
    # Exact URLs are provisioned by the deployment operator, not web users.
    if any(ord(char) <= 32 or ord(char) >= 127 for char in url):
        raise CollectionError("Category URL is not approved.")
    approved = os.environ.get("APPROVED_CATEGORY_URLS", "").split()
    try:
        p = urlsplit(url)
        port = p.port
    except ValueError as exc:
        raise CollectionError("Category URL is not approved.") from exc
    if (url not in approved or p.scheme != "https" or not p.hostname
            or p.path.startswith("//") or p.username is not None or p.password is not None or "#" in url or port not in (None, 443)):
        raise CollectionError("Category URL is not approved.")
    return p

def fetch_category(url):
    p = approved_category(url)
    try:
        addresses = socket.getaddrinfo(p.hostname, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise CollectionError("Category hostname resolution failed.") from exc
    if not addresses or any(
        not ipaddress.ip_address(a[4][0]).is_global
        or ipaddress.ip_address(a[4][0]).is_multicast
        for a in addresses
    ):
        raise CollectionError("Category must resolve exclusively to public addresses.")
    # Pin the validated address while retaining hostname certificate validation.
    address = addresses[0][4][0]
    conn = http.client.HTTPSConnection(p.hostname, timeout=10, context=ssl.create_default_context())
    conn._create_connection = lambda unused, timeout, source_address=None: socket.create_connection((address, 443), timeout, source_address)
    try:
        conn.request("GET", (p.path or "/") + ("?" + p.query if "?" in url else ""), headers={"User-Agent": "DealRadar/1.0", "Accept": "text/html", "Accept-Encoding": "identity"})
        response = conn.getresponse()
        if response.status in (429, 503):
            from .source_cooldown import defer_request
            for retry_after in response.headers.get_all("Retry-After", []):
                defer_request(url, retry_after)
            if response.status == 429:
                raise CollectionError("Retailer rate limit reached; collection stopped.")
            raise CollectionError("Retailer temporarily unavailable; collection stopped.")
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise CollectionError("Retailer did not return an accessible HTML page.")
        if response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise CollectionError("Unsupported content encoding.")
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise CollectionError("Category response exceeds size limit.")
        return decode_category(data, response.headers.get_content_charset())
    except (OSError, http.client.HTTPException) as exc:
        raise CollectionError("Category HTTPS request failed.") from exc
    finally:
        conn.close()


def decode_category(data, charset):
    try:
        return data.decode(charset or "utf-8", errors="replace")
    except (LookupError, UnicodeError) as exc:
        raise CollectionError("Unsupported category character encoding.") from exc
