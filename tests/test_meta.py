import json
import tempfile
import unittest
from io import BytesIO
from ipaddress import ip_network
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from scripts import build_meta as meta


SITES = {
    "facebook": "facebook.com\nfb.watch\nfbcdn.net\nfull:graph.facebook.com\npixel.facebook.com @ads",
    "instagram": "instagram.com",
    "whatsapp": "whatsapp.com",
    "messenger": "messenger.com",
    "meta-ai": "meta.ai\nmuse.ai",
    "threads": "threads.net",
}


def archive(extra=""):
    root = "\n".join("include:" + name for name in SITES)
    data = BytesIO()
    with ZipFile(data, "w") as files:
        prefix = "domain-list-community-master/data/"
        files.writestr(prefix + "meta", root + "\nmeta.com\n" + extra)
        for name, content in SITES.items():
            files.writestr(prefix + name, content)
    return data.getvalue()


def routes(asn=32934, handle="FACEBOOK", ipv4="31.13.64.0/18", ipv6="2a03:2880::/32"):
    return json.dumps({
        "asn": asn, "metadata": {"handle": handle},
        "prefixes": {"ipv4": [ipv4], "ipv6": [ipv6] if ipv6 else []},
    }).encode()


OFFNET = routes(63293, "FACEBOOK-OFFNET", "102.132.112.0/24", "2a03:2887:ff00::/48")


def facebook(*extra):
    rows = ["DOMAIN-SUFFIX,facebook.com", "DOMAIN-SUFFIX,instagram.com", "DOMAIN-SUFFIX,whatsapp.com", *extra]
    return "\n".join(["# NAME: Facebook", f"# TOTAL: {len(rows)}", *rows])


class MetaTests(unittest.TestCase):
    @patch.object(meta.merge, "local", new=lambda _: [])
    def test_graph_domains_and_announced_prefixes(self):
        extra = "full:meta.graph.meta.com\nar.graph.meta.com\nfb.watch\nfull:cdn.example.org\nmetrics.example.org @ads"
        body = meta.build(archive(extra), {32934: routes(), 63293: OFFNET}, facebook())
        rules = meta.lines(body)
        self.assertTrue(body.startswith(f"# Rule Count: {len(rules)}\n"))
        self.assertIn("Copyright (c) 2018-2019 V2Ray", body)
        self.assertIn("CC0 1.0", body)
        self.assertEqual(len(rules), len(set(rules)))
        self.assertEqual({r for r in rules if r.startswith("IP-")}, {
            "IP-CIDR,31.13.64.0/18,no-resolve", "IP-CIDR6,2a03:2880::/32,no-resolve",
            "IP-CIDR,102.132.112.0/24,no-resolve", "IP-CIDR6,2a03:2887:ff00::/48,no-resolve",
        })
        self.assertIn("DOMAIN,cdn.example.org", rules)
        self.assertIn("DOMAIN-SUFFIX,metrics.example.org", rules)
        self.assertFalse(any(r.startswith("DOMAIN-KEYWORD,") for r in rules))
        suffixes = [r.split(",")[1] for r in rules if r.startswith("DOMAIN-SUFFIX,")]
        for host, parent in [("meta.graph.meta.com", "meta.com"), ("ar.graph.meta.com", "meta.com"),
                             ("graph.facebook.com", "facebook.com")]:
            self.assertEqual([s for s in suffixes if host == s or host.endswith("." + s)], [parent])
            self.assertNotIn("DOMAIN," + host, rules)

    def test_whatsapp_keeps_only_reviewed_ranges(self):
        body = meta.build(archive(), {32934: routes(), 63293: OFFNET}, facebook())
        self.assertIn("Copyright (c) 2019 Conners Hua", body)
        networks = [ip_network(s.split(",")[1]) for s in meta.lines(body) if s.startswith("IP-CIDR,")]
        for cidr in ("108.168.176.192/26", "108.168.177.0/27", "108.168.180.96/27", "3.123.36.126/32"):
            self.assertIn(ip_network(cidr), networks)
        self.assertIn("IP-CIDR,169.45.248.118/32,no-resolve", meta.lines(body))
        excluded = ["108.177.8.0/21", "119.235.224.0/24", "119.235.232.0/24", "119.235.236.0/23"]
        for prefix in excluded:
            self.assertFalse(any(net.overlaps(ip_network(prefix)) for net in networks))

    def test_whatsapp_compatibility_tracks_coverage_without_widening(self):
        candidates = ("31.13.64.1/32", "102.132.112.0/24", "192.0.2.8/32", "192.0.2.8/32")
        with patch.object(meta.merge, "local", return_value=[f"IP-CIDR,{c},no-resolve" for c in candidates]):
            body = meta.build(archive(), {32934: routes(), 63293: OFFNET}, facebook())
        rules = meta.lines(body)
        self.assertTrue(body.startswith(f"# Rule Count: {len(rules)}\n"))
        self.assertNotIn("IP-CIDR,31.13.64.1/32,no-resolve", rules)
        self.assertEqual(rules.count("IP-CIDR,102.132.112.0/24,no-resolve"), 1)
        self.assertEqual(rules.count("IP-CIDR,192.0.2.8/32,no-resolve"), 1)

    def test_independent_projects_and_verified_service_domains(self):
        data = archive("react.com\nreactjs.com\nfull:docs.reactjs.org\nparse.com\ninstagr.am\nfull:fbaddins.com")
        rules = meta.lines(meta.build(data, {32934: routes(), 63293: OFFNET}, facebook()))
        for host in ["react.com", "reactjs.com", "docs.reactjs.org", "parse.com"]:
            self.assertFalse(any(r.endswith("," + host) for r in rules))
        for host in ["fbaddins.com", "instagr.am", "whatsapp.biz"]:
            self.assertEqual(rules.count("DOMAIN-SUFFIX," + host), 1)
            self.assertNotIn("DOMAIN," + host, rules)

    def test_supplement_and_local_fallback(self):
        ip = "IP-CIDR,169.45.248.118/32,no-resolve"
        source = facebook("DOMAIN,new.example.org", "DOMAIN-SUFFIX,fbcdn-a.akamaihd.net",
                          "DOMAIN-SUFFIX,facebookquotes4u.com", "DOMAIN-KEYWORD,facebook", ip,
                          "IP-CIDR,169.45.248.96/27,no-resolve", "IP-ASN,32934,no-resolve")
        args = (archive(), {32934: routes(), 63293: OFFNET})
        body = meta.build(*args, source)
        extra, fallback = body.rsplit("# 本地补充", 1)
        self.assertIn(ip, extra.rsplit("# blackmatrix7", 1)[1])
        self.assertNotIn(ip, fallback)
        withdrawn = meta.build(*args, facebook())
        self.assertIn(ip, withdrawn.rsplit("# 本地补充", 1)[1])
        self.assertEqual(set(meta.lines(body)) - set(meta.lines(withdrawn)),
                         {"DOMAIN,new.example.org", "DOMAIN,fbcdn-a.akamaihd.net"})

    def test_invalid_sources_and_download_failure_keep_previous_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Meta.list"
            output.write_text("previous\n")
            for invalid in [routes(asn=1), routes(handle="OTHER"), routes(ipv6=None),
                            routes(ipv4="0.0.0.0/0"), routes(ipv4="192.168.1.0/24"),
                            routes(ipv6="31.13.64.0/18"), b'{"asn":', TimeoutError()]:
                with self.subTest(source=invalid), patch.object(meta, "OUTPUT", output), \
                        patch.object(meta, "download", side_effect=[archive(), invalid, OFFNET, facebook().encode()]):
                    with self.assertRaises(TimeoutError if isinstance(invalid, TimeoutError) else ValueError):
                        meta.main()
                    self.assertEqual(output.read_text(), "previous\n")
            with patch.object(meta, "OUTPUT", output), \
                    patch.object(meta, "download", side_effect=[archive("regexp:.*"), routes(), OFFNET, facebook().encode()]):
                with self.assertRaises(ValueError):
                    meta.main()
                self.assertEqual(output.read_text(), "previous\n")
            for broken in (TimeoutError(), facebook().replace("TOTAL: 3", "TOTAL: 4").encode()):
                with patch.object(meta, "OUTPUT", output), \
                        patch.object(meta, "download", side_effect=[archive(), routes(), OFFNET, broken]):
                    with self.assertRaises((ValueError, TimeoutError)):
                        meta.main()
                    self.assertEqual(output.read_text(), "previous\n")

    def test_unchanged_content_preserves_date(self):
        data = archive()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Meta.list"
            previous = "# Meta\n# Modified: 2020-01-01\n" + meta.build(data, {32934: routes(), 63293: OFFNET}, facebook())
            output.write_text(previous)
            with patch.object(meta, "OUTPUT", output), \
                    patch.object(meta, "download", side_effect=[data, routes(), OFFNET, facebook().encode()]):
                meta.main()
            self.assertEqual(output.read_text(), previous)
