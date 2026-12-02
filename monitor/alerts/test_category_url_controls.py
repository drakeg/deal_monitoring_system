from unittest import TestCase
from unittest.mock import patch

from .live_fetch import CollectionError, approved_category


class CategoryURLControlTests(TestCase):
    def test_rejects_allowlisted_non_whitespace_controls(self):
        for char in ('\x00', '\x01', '\x1b', '\x7f'):
            url = 'https://example.com/' + char + 'category'
            with self.subTest(char=repr(char)), patch('alerts.live_fetch.os.environ', {'APPROVED_CATEGORY_URLS': url}):
                with self.assertRaises(CollectionError):
                    approved_category(url)

    def test_accepts_encoded_space(self):
        url = 'https://example.com/category%20name'
        with patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url}):
            self.assertEqual(approved_category(url).path, '/category%20name')
