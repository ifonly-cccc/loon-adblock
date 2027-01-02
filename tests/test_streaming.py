import io
import json
import tempfile
import unittest
from fnmatch import fnmatchcase
from pathlib import Path
from unittest.mock import patch

from scripts import build_streaming as streaming


def networks():
    return {
        "asn": 15169,
        "prefixes": {
            "ipv4": ["172.110.32.0/21", "216.73.80.0/20", "192.0.2.0/24"],
            "ipv6": ["2620:120:e000::/40", "2001:db8::/32"],
        },
    }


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
        first, last = streaming.merge_domains(existing, incoming)
        self.assertEqual(first, existing[:1])
        self.assertEqual(last, incoming[4:])

    def test_supplement_can_supply_its_own_parent(self):
        incoming = ["DOMAIN,cdn.example.org", "DOMAIN-SUFFIX,example.org"]
        self.assertEqual(list(streaming.merge_domains(incoming)), [incoming[1:]])

    def test_only_brand_tlds_and_domains_from_their_respective_sources(self):
        rule = "DOMAIN-SUFFIX,tiktok.com"
        for url, header, text in [
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-KEYWORD,youtube"),
            (streaming.YOUTUBE, None, rule + "\nUSER-AGENT,*youtube*"),
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-SUFFIX,com"),
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-SUFFIX,google.com"),
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-SUFFIX,gvt1.com"),
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-SUFFIX,gvt2.com"),
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-SUFFIX,video.google.com"),
            (streaming.YOUTUBE, None, rule + "\nIP-CIDR,192.0.2.0/24,no-resolve"),
            (streaming.MEDIA, "# Rule Count:", rule),
            (streaming.MEDIA, "# Rule Count:", "# Rule Count: 2\n" + rule),
            (streaming.TIKTOK, None, "DOMAIN-SUFFIX,other.example"),
            (streaming.TIKTOK, None, rule + "\nDOMAIN-SUFFIX,com"),
            (streaming.TIKTOK, None, rule + "\nIP-CIDR,192.0.2.0/24,no-resolve"),
            (streaming.TIKTOK, None, rule + "\nDOMAIN,other.example,DIRECT"),
        ]:
            with self.subTest(text=text), patch.object(
                streaming, "urlopen", return_value=io.BytesIO(text.encode())
            ):
                with self.assertRaises(ValueError):
                    streaming.download(url, header, {rule})

    def test_only_identified_ios_clients(self):
        patterns = [rule.split(",")[1] for rule in streaming.IOS_CLIENTS]
        for agent in ["com.google.ios.youtube/1.0", "com.google.ios.youtubemusic/1.0 example"]:
            self.assertEqual(sum(fnmatchcase(agent, p) for p in patterns), 1)
        for agent in ["YouTubeHelper", "com.google.ios.youtubeproducer/1.0", "example-youtube/1.0"]:
            self.assertFalse(any(fnmatchcase(agent, p) for p in patterns))

    def test_preserve_other_media_and_reject_partial_updates(self):
        domains = [["DOMAIN-SUFFIX,youtube.com", "DOMAIN,api.example.org"],
                   ["DOMAIN-SUFFIX,netflix.com", "DOMAIN-SUFFIX,youtube.com"],
                   ["DOMAIN-SUFFIX,tiktok.com"]]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Streaming.list"
            with patch.object(streaming, "OUTPUT", output):
                def run(data):
                    with patch.object(streaming, "download", side_effect=domains), patch.object(
                        streaming, "urlopen", return_value=io.BytesIO(json.dumps(data).encode())
                    ):
                        streaming.main()

                run(networks())
                text = output.read_text()
                rules = [line for line in text.splitlines() if line and not line.startswith("#")]
                self.assertIn(f"# Rule Count: {len(rules)}\n", text)
                self.assertEqual(len(rules), len(set(rules)))
                self.assertEqual(set(rules), set(sum(domains, []) + streaming.IOS_CLIENTS) | {
                    "IP-CIDR,172.110.32.0/21,no-resolve", "IP-CIDR,216.73.80.0/20,no-resolve",
                    "IP-CIDR6,2620:120:e000::/40,no-resolve",
                })
                previous = "# Streaming\n# Modified: 2020-01-01\n" + text.split("\n", 2)[2]
                output.write_text(previous)
                run(networks())
                invalid = networks()
                invalid["prefixes"]["ipv6"] = []
                for data in [invalid, dict(networks(), asn=64512)]:
                    with self.assertRaises(ValueError):
                        run(data)
                with patch.object(streaming, "download", side_effect=TimeoutError()), self.assertRaises(TimeoutError):
                    streaming.main()
                self.assertEqual(output.read_text(), previous)
