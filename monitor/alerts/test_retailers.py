from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Retailer

class RetailerTests(TestCase):
    def test_owner_can_create_edit_and_disable_but_other_user_cannot(self):
        owner = get_user_model().objects.create_user("retailer-owner")
        other = get_user_model().objects.create_user("retailer-other")
        self.client.force_login(owner)
        data = {"name": "Example", "website": "https://example.com", "enabled": "on"}
        self.assertRedirects(self.client.post(reverse("retailers"), data), reverse("retailers"))
        item = Retailer.objects.get(owner=owner)
        edit = reverse("edit_retailer", args=[item.pk])
        self.assertRedirects(self.client.post(edit, {**data, "enabled": ""}), reverse("retailers"))
        item.refresh_from_db()
        self.assertFalse(item.enabled)
        self.client.force_login(other)
        self.assertNotContains(self.client.get(reverse("retailers")), "example.com")
        self.assertEqual(self.client.get(edit).status_code, 404)
        self.assertEqual(self.client.post(edit, data).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("retailers")).status_code, 302)
