from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase
from django.utils import timezone
from .models import CategoryRequest
from .source_cooldown import reserve_request, SourceCoolingDown

class SourceCooldownTests(TestCase):
    @patch.dict("os.environ", {"CATEGORY_COOLDOWN_SECONDS": "7200"})
    def test_shared_host_spacing_and_independent_hosts(self):
        reserve_request("https://example.com/camping")
        with self.assertRaises(SourceCoolingDown):
            reserve_request("https://example.com/fitness")
        reserve_request("https://example.org/fitness")
        self.assertEqual(CategoryRequest.objects.count(), 2)
        CategoryRequest.objects.update(attempted_at=timezone.now()-timedelta(hours=3))
        reserve_request("https://example.com/fitness")
        self.assertEqual(CategoryRequest.objects.count(), 2)

    def test_invalid_cooldown_fails_closed(self):
        for value in ("", "invalid", "1" + "0" * 30):
            with self.subTest(value=value), patch.dict("os.environ", {"CATEGORY_COOLDOWN_SECONDS": value}):
                with self.assertRaisesRegex(SourceCoolingDown, "configuration"):
                    reserve_request("https://example.com/camping")
                self.assertFalse(CategoryRequest.objects.exists())
