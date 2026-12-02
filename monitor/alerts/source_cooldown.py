"""Persistent host-wide request spacing, shared by manual and scheduled scans."""
import hashlib
import os
from datetime import timedelta
from urllib.parse import urlsplit
from django.utils import timezone
from .models import CategoryRequest

class SourceCoolingDown(ValueError):
    pass

def reserve_request(url):
    # Caller holds the shared collection lock. Reserve before network I/O,
    # including failed attempts, so retries cannot hammer a retailer.
    host = urlsplit(url).hostname
    key = hashlib.sha256(host.lower().rstrip(".").encode()).hexdigest()
    try:
        interval = max(3600, int(os.environ.get("CATEGORY_COOLDOWN_SECONDS", "3600")))
        spacing = timedelta(seconds=interval)
    except (ValueError, OverflowError) as exc:
        raise SourceCoolingDown("Invalid retailer cooldown configuration; collection disabled.") from exc
    now = timezone.now()
    previous = CategoryRequest.objects.filter(pk=key).first()
    if previous and now - previous.attempted_at < spacing:
        raise SourceCoolingDown("Retailer cooldown active; retry later.")
    CategoryRequest.objects.update_or_create(pk=key, defaults={"attempted_at": now})
