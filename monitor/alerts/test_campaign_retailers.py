from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Campaign, Retailer

class CampaignRetailerTests(TestCase):
    def test_saved_retailer_selection(self):
        owner = get_user_model().objects.create_user("campaign-owner")
        other = get_user_model().objects.create_user("campaign-other")
        saved = Retailer.objects.create(owner=owner, name="My retailer", website="https://example.com")
        foreign = Retailer.objects.create(owner=other, name="Other retailer", website="https://example.org")
        disabled = Retailer.objects.create(owner=owner, name="Disabled", website="https://example.net", enabled=False)
        self.client.force_login(owner)
        data = {"name": "Camping", "retailer": "", "category": "Camping", "event": "Winter", "minimum_discount": 20, "starts_on": "2026-12-01", "ends_on": "2026-12-31", "enabled": "on"}
        for invalid in (foreign, disabled):
            response = self.client.post(reverse("campaigns"), {**data, "saved_retailer": invalid.pk})
            self.assertEqual(response.status_code, 200)
            self.assertFalse(Campaign.objects.exists())
        self.assertRedirects(self.client.post(reverse("campaigns"), {**data, "saved_retailer": saved.pk}), reverse("campaigns"))
        campaign = Campaign.objects.get(owner=owner)
        self.assertEqual(campaign.retailer, saved.name)
        self.assertEqual(campaign.saved_retailer_id, saved.pk)
        saved.name = "Renamed retailer"
        saved.save()
        self.assertContains(self.client.get(reverse("campaigns")), "Renamed retailer")
        saved.delete()
        campaign.refresh_from_db()
        self.assertIsNone(campaign.saved_retailer_id)
        self.assertEqual(campaign.retailer_name, "My retailer")
        self.assertRedirects(self.client.post(reverse("campaigns"), {**data, "retailer": "Manual retailer"}), reverse("campaigns"))
        self.assertTrue(Campaign.objects.filter(owner=owner, retailer="Manual retailer").exists())
