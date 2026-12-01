from unittest.mock import patch
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from alerts.models import Campaign, Deal, CategoryRequest

@patch.dict("os.environ", {"APPROVED_CATEGORY_URLS": "https://example.com/category https://example.com/tools https://example.com/camping"})
class CollectionTests(TestCase):
    def test_active_saved_source_only_and_deduplication(self):
        today = timezone.localdate()
        owner = get_user_model().objects.create_user(username="collector")
        fields = dict(owner=owner, name="Holiday", retailer="Example", category="Tools", event="Sale", starts_on=today, ends_on=today, category_source={"listing_url": "https://example.com/category"})
        active = Campaign.objects.create(**fields)
        Campaign.objects.create(**{**fields, "enabled": False})
        Campaign.objects.create(**{**fields, "starts_on": today-timedelta(days=2), "ends_on": today-timedelta(days=1)})
        row = dict(title="Tool", url="https://example.com/tool", price="10.00", reference_price="20.00")
        with patch("alerts.management.commands.collect_categories.fetch_category", return_value="<html></html>") as fetch, patch("alerts.management.commands.collect_categories.candidates", return_value=[row]):
            call_command("collect_categories")
            call_command("collect_categories")
            self.assertEqual(fetch.call_count, 1)
            CategoryRequest.objects.update(attempted_at=timezone.now()-timedelta(days=1))
            call_command("collect_categories")
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(Deal.objects.count(), 1)
        self.assertEqual(Deal.objects.get().campaign, active)

    @patch.dict("os.environ", {"CATEGORY_COOLDOWN_SECONDS": "3600"})
    def test_shared_host_campaigns_take_turns(self):
        today = timezone.localdate()
        owner = get_user_model().objects.create_user(username="fair-collector")
        fields = dict(owner=owner, name="Holiday", retailer="Example", category="Tools", event="Sale", starts_on=today, ends_on=today)
        urls = ["https://example.com/tools", "https://example.com/camping"]
        for url in urls:
            Campaign.objects.create(**fields, category_source={"listing_url": url})
        with patch("alerts.management.commands.collect_categories.fetch_category", return_value="<html></html>") as fetch, patch("alerts.management.commands.collect_categories.candidates", return_value=[]):
            for _ in range(3):
                call_command("collect_categories")
                CategoryRequest.objects.update(attempted_at=timezone.now()-timedelta(hours=2))
        self.assertEqual([call.args[0] for call in fetch.call_args_list], [urls[0], urls[1], urls[0]])

    def test_revoked_source_does_not_consume_approved_host_slot(self):
        today = timezone.localdate()
        owner = get_user_model().objects.create_user(username="revoked-collector")
        fields = dict(owner=owner, name="Sale", retailer="Example", category="Tools", event="Sale", starts_on=today, ends_on=today)
        Campaign.objects.create(**fields, category_source={"listing_url": "https://example.com/revoked"})
        Campaign.objects.create(**fields, category_source={"listing_url": "https://example.com/category"})
        from django.core.management.base import CommandError
        with patch("alerts.management.commands.collect_categories.fetch_category", return_value="<html></html>") as fetch, patch("alerts.management.commands.collect_categories.candidates", return_value=[]):
            with self.assertRaises(CommandError):
                call_command("collect_categories")
        fetch.assert_called_once_with("https://example.com/category")
        self.assertEqual(CategoryRequest.objects.count(), 1)
