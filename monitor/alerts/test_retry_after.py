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
