import io
import json
import tempfile
import unittest
from fnmatch import fnmatchcase
from pathlib import Path
from unittest.mock import patch

from scripts import build_streaming as streaming


def supplement(*extra):
    rows = ["DOMAIN-SUFFIX,youtube.com", "DOMAIN-SUFFIX,googlevideo.com", *extra]
    return "\n".join(["# NAME: YouTube", f"# TOTAL: {len(rows)}", *rows])


def sources():
    return {
        streaming.YOUTUBE: "DOMAIN-SUFFIX,youtube.com\nDOMAIN-SUFFIX,googlevideo.com\n"
                           "DOMAIN-SUFFIX,ytimg.com\nDOMAIN,youtubei.googleapis.com\n"
                           "DOMAIN,yt3.googleusercontent.com",
        streaming.MEDIA: "# Rule Count: 4\nDOMAIN-SUFFIX,netflix.com\nDOMAIN-SUFFIX,disneyplus.com\n"
                         "DOMAIN-SUFFIX,primevideo.com\nDOMAIN-SUFFIX,youtube.com",
        streaming.TIKTOK: "DOMAIN-SUFFIX,tiktok.com\nDOMAIN-SUFFIX,tiktokcdn.com\n"
                          "DOMAIN-SUFFIX,tiktokv.com\nDOMAIN-SUFFIX,ttlivecdn.com",
        streaming.GOOGLE_PREFIXES: json.dumps(networks()),
        streaming.YOUTUBE_SUPPLEMENT: supplement(),
    }


def run_build(output, inputs):
    def response(url, timeout):
        data = inputs[url]
        if isinstance(data, Exception):
            raise data
        return io.BytesIO(data.encode())

    with patch.object(streaming, "OUTPUT", output), patch.object(streaming, "urlopen", side_effect=response):
        streaming.main()
    return output.read_text()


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
        first, last = streaming.merge.combine("Streaming", existing, incoming)
        self.assertEqual(first, existing[:1])
        self.assertEqual(last, incoming[4:])

    def test_supplement_can_supply_its_own_parent(self):
        incoming = ["DOMAIN,cdn.example.org", "DOMAIN-SUFFIX,example.org"]
        self.assertEqual(streaming.merge.combine("Streaming", incoming), [incoming[1:]])

    def test_only_brand_tlds_and_domains_from_their_respective_sources(self):
        rule = "DOMAIN-SUFFIX,tiktok.com"
        for url, header, text in [
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-KEYWORD,youtube"),
            (streaming.YOUTUBE, None, rule + "\nUSER-AGENT,*youtube*"),
            (streaming.YOUTUBE, None, rule + "\nDOMAIN-SUFFIX,com"),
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
        patterns = [rule.split(",")[1] for rule in streaming.merge.local("Streaming")
                    if rule.startswith("USER-AGENT,")]
        for agent in ["com.google.ios.youtube/1.0", "com.google.ios.youtubemusic/1.0 example"]:
            self.assertEqual(sum(fnmatchcase(agent, p) for p in patterns), 1)
        for agent in ["YouTubeHelper", "com.google.ios.youtubeproducer/1.0", "example-youtube/1.0"]:
            self.assertFalse(any(fnmatchcase(agent, p) for p in patterns))

    @patch.object(streaming.merge, "local", new=lambda _: ["USER-AGENT,com.google.ios.youtube/*"])
    def test_preserve_other_media_and_reject_partial_updates(self):
        inputs = sources()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Streaming.list"
            text = run_build(output, inputs)
            rules = [line for line in text.splitlines() if line and not line.startswith("#")]
            self.assertIn(f"# Rule Count: {len(rules)}\n", text)
            self.assertEqual(len(rules), len(set(rules)))
            domains = {row for src in inputs.values() for row in src.splitlines() if row.startswith("DOMAIN")}
            self.assertEqual(set(rules), domains | {
                "USER-AGENT,com.google.ios.youtube/*",
                "IP-CIDR,172.110.32.0/21,no-resolve", "IP-CIDR,216.73.80.0/20,no-resolve",
                "IP-CIDR6,2620:120:e000::/40,no-resolve",
            })
            previous = "# Streaming\n# Modified: 2020-01-01\n" + text.split("\n", 2)[2]
            output.write_text(previous)
            self.assertEqual(run_build(output, inputs), previous)
            invalid = networks()
            invalid["prefixes"]["ipv6"] = []
            for url, value in [
                (streaming.GOOGLE_PREFIXES, json.dumps(invalid)),
                (streaming.GOOGLE_PREFIXES, json.dumps(dict(networks(), asn=64512))),
                (streaming.YOUTUBE_SUPPLEMENT, supplement() + "\nDOMAIN,extra.example"),
                (streaming.YOUTUBE_SUPPLEMENT, TimeoutError()),
                (streaming.YOUTUBE, TimeoutError()),
            ]:
                with self.subTest(url=url, value=value), self.assertRaises(
                    TimeoutError if isinstance(value, TimeoutError) else ValueError
                ):
                    run_build(output, {**inputs, url: value})
                self.assertEqual(output.read_text(), previous)

    def test_known_exclusions_do_not_block_new_rules(self):
        inputs = sources()
        inputs[streaming.YOUTUBE] += "\nDOMAIN-SUFFIX,gvt1.com\nDOMAIN-SUFFIX,googleapis.com"
        inputs[streaming.MEDIA] = inputs[streaming.MEDIA].replace("Count: 4", "Count: 6") + (
            "\nDOMAIN,cdn.gvt2.com\nDOMAIN,music.google.com"
        )
        inputs[streaming.TIKTOK] += "\nDOMAIN-SUFFIX,video.google.com"
        inputs[streaming.YOUTUBE_SUPPLEMENT] = supplement(
            "DOMAIN-SUFFIX,google.com", "DOMAIN-SUFFIX,googleusercontent.com",
            "DOMAIN-SUFFIX,edge.gvt1.com", "DOMAIN,video.google.com",
            "DOMAIN-KEYWORD,youtube", "USER-AGENT,*youtube*", "IP-CIDR,192.0.2.8/32,no-resolve",
            "DOMAIN,img.ytimg.com", "DOMAIN,media.example.org",
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Streaming.list"
            text = run_build(output, inputs)
            original = run_build(output, sources())
        rules = {line for line in text.splitlines() if line and not line.startswith("#")}
        expected = {line for line in original.splitlines() if line and not line.startswith("#")}
        self.assertEqual(rules, expected | {"DOMAIN,music.google.com", "DOMAIN,media.example.org"})
        self.assertIn("# blackmatrix7 · YouTube · GPL v2", text)
        self.assertIn(f"# {streaming.YOUTUBE_SUPPLEMENT}\nDOMAIN,media.example.org", text)

    def test_excluded_updates_do_not_change_published_content_or_date(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Streaming.list"
            inputs = sources()
            text = run_build(output, inputs)
            previous = "# Streaming\n# Modified: 2020-01-01\n" + text.split("\n", 2)[2]
            output.write_text(previous)
            inputs[streaming.YOUTUBE_SUPPLEMENT] = supplement(
                "DOMAIN,cdn.GVT1.com", "DOMAIN-SUFFIX,gvt2.com", "DOMAIN-KEYWORD,youtube",
            )
            self.assertEqual(run_build(output, inputs), previous)
