from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Campaign, Deal


class SourceRemovalTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="source-owner", password="test-password")
        self.other = get_user_model().objects.create_user(username="source-other", password="test-password")
        self.campaign = Campaign.objects.create(
            owner=self.owner, name="Holiday", retailer="Example", category="Tools",
            event="Holiday", starts_on=date(2026, 1, 1), ends_on=date(2026, 12, 31),
            category_source={"listing_url": "https://example.com/tools"},
        )
        self.url = reverse("category_import", args=[self.campaign.pk])
        self.client.force_login(self.owner)

    def test_remove_preserves_deals(self):
        deal = Deal.objects.create(campaign=self.campaign, title="Tool",
                                   url="https://example.com/tool", price=Decimal("10"),
                                   reference_price=Decimal("20"), observed_at=timezone.now())
        response = self.client.post(self.url, {"action": "remove_source"})
        self.assertRedirects(response, reverse("deals", args=[self.campaign.pk]), fetch_redirect_response=False)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.category_source, {})
        self.assertTrue(Deal.objects.filter(pk=deal.pk).exists())

    def test_get_does_not_remove(self):
        self.client.get(self.url, {"action": "remove_source"})
        self.campaign.refresh_from_db()
        self.assertTrue(self.campaign.category_source)

    def test_other_owner_cannot_remove(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url, {"action": "remove_source"}).status_code, 404)
        self.campaign.refresh_from_db()
        self.assertTrue(self.campaign.category_source)

    def test_busy_collection_preserves_source(self):
        with patch("alerts.category_import.collection_lock") as lock:
            lock.return_value.__enter__.return_value = False
            self.assertEqual(self.client.post(self.url, {"action": "remove_source"}).status_code, 409)
        self.campaign.refresh_from_db()
        self.assertTrue(self.campaign.category_source)
