import json
import tempfile
import unittest
from io import BytesIO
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


class MetaTests(unittest.TestCase):
    def test_graph_domains_and_announced_prefixes(self):
        extra = "full:meta.graph.meta.com\nar.graph.meta.com\nfb.watch\nfull:cdn.example.org\nmetrics.example.org @ads"
        body = meta.build(archive(extra), {32934: routes(), 63293: OFFNET})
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

    def test_independent_projects_and_verified_service_domains(self):
        data = archive("react.com\nreactjs.com\nfull:docs.reactjs.org\nparse.com\ninstagr.am\nfull:fbaddins.com")
        rules = list(meta.domain_rules(data))
        for host in ["react.com", "reactjs.com", "docs.reactjs.org", "parse.com"]:
            self.assertFalse(any(r.endswith("," + host) for r in rules))
        for host in ["fbaddins.com", "instagr.am", "whatsapp.biz"]:
            self.assertEqual(rules.count("DOMAIN-SUFFIX," + host), 1)
            self.assertNotIn("DOMAIN," + host, rules)

    def test_invalid_sources_and_download_failure_keep_previous_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Meta.list"
            output.write_text("previous\n")
            for invalid in [routes(asn=1), routes(handle="OTHER"), routes(ipv6=None),
                            routes(ipv4="0.0.0.0/0"), routes(ipv4="192.168.1.0/24"),
                            routes(ipv6="31.13.64.0/18"), b'{"asn":', TimeoutError()]:
                with self.subTest(source=invalid), patch.object(meta, "OUTPUT", output), \
                        patch.object(meta, "download", side_effect=[archive(), invalid, OFFNET]):
                    with self.assertRaises(TimeoutError if isinstance(invalid, TimeoutError) else ValueError):
                        meta.main()
                    self.assertEqual(output.read_text(), "previous\n")
            with patch.object(meta, "OUTPUT", output), \
                    patch.object(meta, "download", side_effect=[archive("regexp:.*"), routes(), OFFNET]):
                with self.assertRaises(ValueError):
                    meta.main()
                self.assertEqual(output.read_text(), "previous\n")

    def test_unchanged_content_preserves_date(self):
        data = archive()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Meta.list"
            previous = "# Meta\n# Modified: 2020-01-01\n" + meta.build(data, {32934: routes(), 63293: OFFNET})
            output.write_text(previous)
            with patch.object(meta, "OUTPUT", output), \
                    patch.object(meta, "download", side_effect=[data, routes(), OFFNET]):
                meta.main()
            self.assertEqual(output.read_text(), previous)
