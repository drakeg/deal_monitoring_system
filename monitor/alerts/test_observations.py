from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import Campaign, Deal
from .observations import record_deal

class ObservationTests(TestCase):
    def test_history_survives_price_update(self):
        user = get_user_model().objects.create_user("history-owner")
        campaign = Campaign.objects.create(owner=user, name="Sale", retailer="Example", category="Camping", event="Sale", starts_on=date(2026,11,1), ends_on=date(2026,12,1))
        row = {"title":"Tent", "url":"https://example.com/tent", "price":Decimal("80"), "reference_price":Decimal("100")}
        record_deal(campaign, row, "html_export")
        row["price"] = Decimal("60")
        deal = record_deal(campaign, row, "live")
        self.assertEqual(Deal.objects.count(), 1)
        self.assertEqual(list(deal.observations.values_list("price", "source")), [(Decimal("60"), "live"), (Decimal("80"), "html_export")])
