import hashlib
import os
import ssl
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from client import Client, PinnedContext

ENV = {'SYNOLOGY_BASE_URL': 'https://nas.example:5001', 'SYNOLOGY_USERNAME': 'u', 'SYNOLOGY_PASSWORD': 'p'}


class PinTests(unittest.TestCase):
    def test_accepts_only_the_pinned_certificate(self):
        closed = []
        wrapped = SimpleNamespace(getpeercert=lambda binary: b'certificate', close=lambda: closed.append(1))
        with patch.object(ssl.SSLContext, 'wrap_socket', return_value=wrapped):
            self.assertIs(PinnedContext(hashlib.sha256(b'certificate').hexdigest()).wrap_socket(None), wrapped)
            self.assertEqual(closed, [])
            with self.assertRaises(ssl.SSLCertVerificationError):
                PinnedContext('0' * 64).wrap_socket(None)
            self.assertEqual(closed, [1])
        with self.assertRaises(ValueError):
            PinnedContext('short')

    def test_pin_wins_over_insecure_tls(self):
        with patch.dict(os.environ, {**ENV, 'SYNOLOGY_CERT_SHA256': '0' * 64, 'SYNOLOGY_INSECURE_TLS': 'true'}):
            self.assertIsInstance(Client('test').context, PinnedContext)

    def test_verification_is_the_default(self):
        with patch.dict(os.environ, ENV):
            os.environ.pop('SYNOLOGY_CERT_SHA256', None)
            os.environ.pop('SYNOLOGY_INSECURE_TLS', None)
            self.assertEqual(Client('test').context.verify_mode, ssl.CERT_REQUIRED)


if __name__ == '__main__':
    unittest.main()
