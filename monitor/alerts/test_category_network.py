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

    @patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url})
    @patch('http.client.HTTPSConnection')
    @patch('socket.getaddrinfo')
    def test_multicast_dns_answers_rejected(self, resolver, connection):
        for family, address in [(socket.AF_INET, '224.0.0.1'), (socket.AF_INET6, 'ff0e::1')]:
            with self.subTest(address=address):
                resolver.return_value = [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 443)), (family, socket.SOCK_STREAM, 6, '', (address, 443))]
                with self.assertRaisesRegex(CollectionError, 'public addresses'):
                    fetch_category(self.url)
                connection.assert_not_called()

    @patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url})
    @patch('socket.getaddrinfo', return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 443))])
    @patch('http.client.HTTPSConnection')
    @patch('alerts.source_cooldown.defer_request')
    def test_rate_limited_response_stops_without_retry(self, defer, connection, resolver):
        conn = connection.return_value
        response = conn.getresponse.return_value
        response.status = 429
        response.headers.get_all.return_value = ['7200']
        with self.assertRaisesRegex(CollectionError, 'rate limit reached'):
            fetch_category(self.url)
        response.headers.get_all.assert_called_once_with('Retry-After', [])
        defer.assert_called_once_with(self.url, '7200')
        conn.request.assert_called_once()
        response.read.assert_not_called()
        conn.close.assert_called_once()

    @patch('socket.getaddrinfo')
    def test_empty_url_credentials_rejected_before_network(self, resolver):
        for url in ('https://@example.com/items', 'https://:@example.com/items'):
            with self.subTest(url=url), patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url}):
                with self.assertRaisesRegex(CollectionError, 'not approved'):
                    fetch_category(url)
        resolver.assert_not_called()

    @patch('socket.getaddrinfo')
    def test_fragment_delimiter_rejected_before_network(self, resolver):
        for url in ('https://example.com/items#', 'https://example.com/items#section'):
            with self.subTest(url=url), patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url}):
                with self.assertRaisesRegex(CollectionError, 'not approved'):
                    fetch_category(url)
        resolver.assert_not_called()

    @patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url + '?'})
    @patch('socket.getaddrinfo', return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 443))])
    @patch('http.client.HTTPSConnection')
    def test_empty_query_preserved_in_request(self, connection, resolver):
        conn = connection.return_value
        conn.getresponse.return_value.status = 404
        with self.assertRaisesRegex(CollectionError, 'accessible HTML'):
            fetch_category(self.url + '?')
        self.assertEqual(conn.request.call_args.args[:2], ('GET', '/items?'))
        conn.close.assert_called_once()

    @patch('socket.getaddrinfo')
    def test_double_slash_path_rejected_before_network(self, resolver):
        url = 'https://example.com//items'
        with patch.dict('os.environ', {'APPROVED_CATEGORY_URLS': url}):
            with self.assertRaisesRegex(CollectionError, 'not approved'):
                fetch_category(url)
        resolver.assert_not_called()
