from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from .models import Campaign, Deal, PriceObservation

class HistoryTests(TestCase):
    def test_live_comparison_and_owner_isolation(self):
        owner = get_user_model().objects.create_user("history-owner")
        other = get_user_model().objects.create_user("history-other")
        now = timezone.now()
        campaign = Campaign.objects.create(owner=owner, name="Sale", retailer="Example", category="Camping", event="Sale", starts_on=now.date(), ends_on=now.date())
        deal = Deal.objects.create(campaign=campaign, title="Tent", url="https://example.com/tent", price=60, reference_price=100, observed_at=now)
        for price, source, days in [(80,"live",2),(20,"manual",1),(60,"live",0)]:
            PriceObservation.objects.create(deal=deal, price=price, reference_price=100, source=source, observed_at=now-timedelta(days=days))
        self.client.force_login(owner)
        response = self.client.get(f"/deals/{deal.pk}/history/")
        self.assertEqual(response.context["previous_low"], Decimal("80"))
        self.assertEqual(response.context["drop"], Decimal("25"))
        self.client.force_login(other)
        self.assertEqual(self.client.get(f"/deals/{deal.pk}/history/").status_code,404)
