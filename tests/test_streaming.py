import io
import unittest
from unittest.mock import patch

from scripts import build_streaming as streaming


class StreamingTests(unittest.TestCase):
    def test_domain_coverage(self):
        existing = ["DOMAIN-SUFFIX,tiktok.com", "DOMAIN,exact.example"]
        incoming = [
            "DOMAIN-SUFFIX,TikTok.com",
            "DOMAIN-SUFFIX,ads.tiktok.com",
            "DOMAIN,api.ads.tiktok.com",
            "DOMAIN,exact.example",
            "DOMAIN-SUFFIX,exact.example",
            "DOMAIN,other-tiktok.com",
            "DOMAIN,roovza.launches.appsflyersdk.com",
        ]
        self.assertEqual(list(streaming.tiktok_additions(existing, incoming)), incoming[4:])

    def test_supplement_can_supply_its_own_parent(self):
        incoming = ["DOMAIN,cdn.example.org", "DOMAIN-SUFFIX,example.org"]
        self.assertEqual(list(streaming.tiktok_additions([], incoming)), incoming[1:])

    def test_counts_and_tiktok_format(self):
        rule = "DOMAIN-SUFFIX,tiktok.com"
        for url, header, text in [
            (streaming.YOUTUBE, "# TOTAL:", rule),
            (streaming.MEDIA, "# Rule Count:", "# Rule Count: 2\n" + rule),
            (streaming.TIKTOK, None, "DOMAIN-SUFFIX,other.example"),
            (streaming.TIKTOK, None, rule + "\nDOMAIN-SUFFIX,com"),
            (streaming.TIKTOK, None, rule + "\nIP-CIDR,1.2.3.4/32,no-resolve"),
            (streaming.TIKTOK, None, rule + "\nDOMAIN,other.example,DIRECT"),
        ]:
            with self.subTest(text=text), patch.object(
                streaming, "urlopen", return_value=io.BytesIO(text.encode())
            ):
                with self.assertRaises(ValueError):
                    streaming.download(url, header, {rule})
