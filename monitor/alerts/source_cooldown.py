"""Persistent host-wide request spacing, shared by manual and scheduled scans."""
import hashlib
import os
from datetime import timedelta, timezone as utc
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from django.utils import timezone
from .models import CategoryRequest

class SourceCoolingDown(ValueError):
    pass

def source_key(url):
    return hashlib.sha256(urlsplit(url).hostname.lower().rstrip('.').encode()).hexdigest()


def reserve_request(url):
    # Caller holds the shared collection lock. Reserve before network I/O,
    # including failed attempts, so retries cannot hammer a retailer.
    key = source_key(url)
    try:
        interval = max(3600, int(os.environ.get("CATEGORY_COOLDOWN_SECONDS", "3600")))
        spacing = timedelta(seconds=interval)
    except (ValueError, OverflowError) as exc:
        raise SourceCoolingDown("Invalid retailer cooldown configuration; collection disabled.") from exc
    now = timezone.now()
    previous = CategoryRequest.objects.filter(pk=key).first()
    if previous and (now - previous.attempted_at < spacing or
                     (previous.retry_after and now < previous.retry_after)):
        raise SourceCoolingDown("Retailer cooldown active; retry later.")
    CategoryRequest.objects.update_or_create(pk=key, defaults={"attempted_at": now})


def defer_request(url, header):
    if not header:
        return
    header = header.strip(' \t')
    if not header:
        return
    now = timezone.now()
    try:
        if header.isascii() and header.isdecimal():
            try:
                deadline = now + timedelta(seconds=int(header.lstrip('0') or '0'))
            except (ValueError, OverflowError):
                # A valid but unrepresentable delay must not permit early retries.
                deadline = now.replace(year=9999, month=12, day=31, hour=0, minute=0, second=0, microsecond=0)
        else:
            deadline = parsedate_to_datetime(header)
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=utc.utc)
    except (ValueError, TypeError, OverflowError):
        return
    # Normalize before comparison and persistence; extreme timezone offsets
    # can otherwise overflow when the database converts to UTC.
    try:
        deadline = deadline.astimezone(utc.utc)
    except OverflowError:
        deadline = now.replace(year=9999, month=12, day=31, hour=0, minute=0, second=0, microsecond=0)
    if deadline > now:
        CategoryRequest.objects.filter(pk=source_key(url), retry_after__isnull=True).update(retry_after=deadline)
        CategoryRequest.objects.filter(pk=source_key(url), retry_after__lt=deadline).update(retry_after=deadline)
