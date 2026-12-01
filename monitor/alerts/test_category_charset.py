from unittest import TestCase

from .live_fetch import CollectionError, decode_category


class CategoryCharsetTests(TestCase):
    def test_unknown_and_non_text_encodings(self):
        for charset in ('not-a-real-charset', 'base64'):
            with self.subTest(charset=charset), self.assertRaises(CollectionError):
                decode_category(b'example', charset)

    def test_supported_encodings(self):
        self.assertEqual(decode_category(b'hello', None), 'hello')
        self.assertEqual(decode_category(b'\xe9', 'latin-1'), '\u00e9')
