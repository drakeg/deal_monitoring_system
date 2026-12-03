from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from .source_cooldown import reserve_request, defer_request, SourceCoolingDown
from .models import CategoryRequest


class RetryAfterTests(TestCase):
    def test_shared_host_deadline(self):
        url = 'https://example.com/a'
        reserve_request(url)
        defer_request(url, '7200')
        CategoryRequest.objects.update(attempted_at=timezone.now()-timedelta(hours=2))
        with self.assertRaises(SourceCoolingDown):
            reserve_request('https://example.com/b')
        reserve_request('https://other.example/a')

    def test_invalid_header_keeps_normal_cooldown(self):
        url = 'https://example.com/a'
        reserve_request(url)
        defer_request(url, 'invalid')
        self.assertIsNone(CategoryRequest.objects.get().retry_after)

    def test_service_unavailable_persists_deadline(self):
        from unittest.mock import patch, MagicMock
        from .live_fetch import fetch_category, CollectionError
        url = "https://example.com/a"
        reserve_request(url)
        response = MagicMock(status=503)
        response.headers.get_all.return_value = ["7200", "3600"]
        with patch.dict("os.environ", {"APPROVED_CATEGORY_URLS": url}), patch("alerts.live_fetch.socket.getaddrinfo", return_value=[(0, 0, 0, "", ("8.8.8.8", 443))]), patch("alerts.live_fetch.http.client.HTTPSConnection") as connection:
            connection.return_value.getresponse.return_value = response
            with self.assertRaisesRegex(CollectionError, "temporarily unavailable"):
                fetch_category(url)
            response.read.assert_not_called()
        self.assertGreater(CategoryRequest.objects.get().retry_after, timezone.now() + timedelta(hours=1))

    def test_http_date_never_shortens_deadline(self):
        from email.utils import format_datetime
        url = "https://example.com/a"
        reserve_request(url)
        deadline = (timezone.now() + timedelta(hours=4)).replace(microsecond=0)
        defer_request(url, format_datetime(deadline, usegmt=True))
        defer_request(url, "7200")
        self.assertEqual(CategoryRequest.objects.get().retry_after, deadline)

    def test_padded_delta_seconds(self):
        url = 'https://example.com/a'
        reserve_request(url)
        defer_request(url, ' \t7200\t ')
        self.assertGreater(CategoryRequest.objects.get().retry_after, timezone.now() + timedelta(hours=1))

    def test_unrepresentable_delta_fails_closed(self):
        url = 'https://example.com/a'
        reserve_request(url)
        defer_request(url, '9' * 100)
        CategoryRequest.objects.update(attempted_at=timezone.now()-timedelta(hours=2))
        with self.assertRaises(SourceCoolingDown):
            reserve_request(url)
        self.assertEqual(CategoryRequest.objects.get().retry_after.year, 9999)

    def test_http_date_offset_overflow_fails_closed(self):
        url = 'https://example.com/a'
        reserve_request(url)
        defer_request(url, 'Fri, 31 Dec 9999 23:59:59 -0100')
        self.assertEqual(CategoryRequest.objects.get().retry_after.year, 9999)
        CategoryRequest.objects.update(attempted_at=timezone.now()-timedelta(hours=2))
        with self.assertRaises(SourceCoolingDown):
            reserve_request(url)

    def test_long_zero_padded_delay_remains_representable(self):
        url = 'https://example.com/a'
        reserve_request(url)
        before = timezone.now()
        defer_request(url, '0' * 5000 + '7200')
        deadline = CategoryRequest.objects.get().retry_after
        self.assertGreaterEqual(deadline, before + timedelta(hours=2))
        self.assertLessEqual(deadline, timezone.now() + timedelta(hours=2))
