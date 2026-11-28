from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from alerts.models import Campaign, Deal
from alerts.category_import import candidates
from alerts.live_fetch import fetch_category
from alerts.collection_lock import collection_lock

class Command(BaseCommand):
    help = "Collect saved, authorized category sources for active campaigns once."

    def handle(self, *args, **options):
        with collection_lock() as acquired:
            if not acquired:
                self.stdout.write("Another category collection is active; skipping cycle")
                return
            self.collect()

    def collect(self):
        today = timezone.localdate()
        failed = 0
        for campaign in Campaign.objects.filter(enabled=True, starts_on__lte=today, ends_on__gte=today).order_by("pk").iterator():
            if not campaign.category_source:
                continue
            try:
                data = dict(campaign.category_source)
                data["html"] = fetch_category(data["listing_url"])
                rows = list(candidates(data))
                with transaction.atomic():
                    for row in rows:
                        Deal.objects.update_or_create(campaign=campaign, url=row["url"], defaults={**row, "observed_at": timezone.now()})
                    Campaign.objects.filter(pk=campaign.pk).update(last_scan_at=timezone.now(), last_scan_status="success" if rows else "empty", last_scan_count=len(rows))
                self.stdout.write(f"Campaign {campaign.pk}: {len(rows)} observations")
            except Exception:
                Campaign.objects.filter(pk=campaign.pk).update(last_scan_at=timezone.now(), last_scan_status="failed", last_scan_count=0)
                failed += 1
                self.stderr.write(f"Campaign {campaign.pk}: collection failed")
        if failed:
            raise CommandError(f"{failed} campaign collections failed")
