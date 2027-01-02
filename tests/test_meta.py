import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from scripts import build_meta as meta


LOON = """# TOTAL: 9
DOMAIN-SUFFIX,facebook.com
DOMAIN-SUFFIX,meta.com
DOMAIN-SUFFIX,instagram.com
DOMAIN-SUFFIX,whatsapp.com
DOMAIN-SUFFIX,fbcdn.net
DOMAIN-KEYWORD,facebook
DOMAIN-KEYWORD,fbcdn
IP-ASN,32934,no-resolve
IP-CIDR,31.13.64.0/18,no-resolve
"""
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


class MetaTests(unittest.TestCase):
    def test_graph_hosts_use_parent_suffixes_and_shared_ips_keep_no_resolve(self):
        extra = "full:meta.graph.meta.com\nar.graph.meta.com\nfb.watch\nfull:cdn.example.org\nmetrics.example.org @ads"
        body = meta.build(LOON, archive(extra))
        rules = meta.lines(body)
        self.assertTrue(body.startswith(f"# Rule Count: {len(rules)}\n"))
        self.assertIn("Copyright (c) 2018-2019 V2Ray", body)
        self.assertEqual(len(rules), len(set(rules)))
        self.assertEqual(set(rules), set(meta.lines(LOON)) | {
            "DOMAIN-SUFFIX,fb.watch", "DOMAIN-SUFFIX,messenger.com", "DOMAIN-SUFFIX,meta.ai",
            "DOMAIN-SUFFIX,muse.ai", "DOMAIN-SUFFIX,threads.net", "DOMAIN,cdn.example.org",
            "DOMAIN-SUFFIX,metrics.example.org",
        })
        suffixes = [r.split(",")[1] for r in rules if r.startswith("DOMAIN-SUFFIX,")]
        for host, parent in [("meta.graph.meta.com", "meta.com"), ("ar.graph.meta.com", "meta.com"),
                             ("graph.facebook.com", "facebook.com")]:
            self.assertEqual([s for s in suffixes if host == s or host.endswith("." + s)], [parent])

    def test_invalid_sources_and_download_failure_keep_previous_file(self):
        extra = LOON.replace("TOTAL: 9", "TOTAL: 10")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Meta.list"
            output.write_text("previous\n")
            for name, sources in [
                ("truncated", [extra.encode(), archive()]),
                ("resolve", [(extra + "IP-CIDR,31.13.64.0/19").encode(), archive()]),
                ("wide", [(extra + "IP-CIDR,0.0.0.0/0,no-resolve").encode(), archive()]),
                ("policy", [(extra + "DOMAIN,cdn.example.org,DIRECT").encode(), archive()]),
                ("unknown", [LOON.encode(), archive("regexp:.*")]),
                ("download", [LOON.encode(), TimeoutError()]),
            ]:
                with self.subTest(name=name), patch.object(meta, "OUTPUT", output), \
                        patch.object(meta, "download", side_effect=sources):
                    with self.assertRaises(TimeoutError if name == "download" else ValueError):
                        meta.main()
                    self.assertEqual(output.read_text(), "previous\n")

    def test_unchanged_content_preserves_date(self):
        data = archive()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Meta.list"
            previous = "# Meta\n# Modified: 2020-01-01\n" + meta.build(LOON, data)
            output.write_text(previous)
            with patch.object(meta, "OUTPUT", output), \
                    patch.object(meta, "download", side_effect=[LOON.encode(), data]):
                meta.main()
            self.assertEqual(output.read_text(), previous)
