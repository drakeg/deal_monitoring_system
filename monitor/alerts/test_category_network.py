import http.client
import socket
from unittest import TestCase
from unittest.mock import patch

from .live_fetch import CollectionError, fetch_category


class CategoryNetworkTests(TestCase):
    url = 'https://example.com/items'

    @patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url})
    @patch('socket.getaddrinfo', side_effect=socket.gaierror('offline'))
    def test_dns_failure(self, resolver):
        with self.assertRaisesRegex(CollectionError, 'resolution failed'):
            fetch_category(self.url)

    @patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url})
    @patch('socket.getaddrinfo', return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 443))])
    @patch('http.client.HTTPSConnection')
    def test_http_failure_closes_connection(self, connection, resolver):
        conn = connection.return_value
        conn.getresponse.side_effect = http.client.RemoteDisconnected('offline')
        with self.assertRaisesRegex(CollectionError, 'HTTPS request failed'):
            fetch_category(self.url)
        conn.close.assert_called_once()

    @patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': 'https://example.com/café'})
    @patch('socket.getaddrinfo')
    def test_raw_unicode_url_rejected_before_network(self, resolver):
        with self.assertRaisesRegex(CollectionError, 'not approved'):
            fetch_category('https://example.com/café')
        resolver.assert_not_called()
