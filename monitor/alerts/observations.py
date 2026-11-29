from django.db import transaction
from django.utils import timezone
from .models import Deal, PriceObservation

@transaction.atomic
def record_deal(campaign, row, source):
    now = timezone.now()
    deal, _ = Deal.objects.update_or_create(campaign=campaign, url=row["url"], defaults={**row, "observed_at": now})
    PriceObservation.objects.create(deal=deal, price=deal.price, reference_price=deal.reference_price, observed_at=now, source=source)
    return deal
