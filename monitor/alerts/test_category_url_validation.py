import os
from unittest import TestCase
from unittest.mock import patch

from .live_fetch import CollectionError, approved_category


class CategoryURLValidationTests(TestCase):
    def test_malformed_approved_urls_are_collection_errors(self):
        for url in ('https://example.com:invalid/items', 'https://[broken/items'):
            with self.subTest(url=url), patch.dict(os.environ, {'APPROVED_CATEGORY_URLS': url}):
                with self.assertRaises(CollectionError):
                    approved_category(url)

    def test_valid_approved_url(self):
        url = 'https://example.com/items'
        with patch.dict(os.environ, {'APPROVED_CATEGORY_URLS': url}):
            self.assertEqual(approved_category(url).hostname, 'example.com')
