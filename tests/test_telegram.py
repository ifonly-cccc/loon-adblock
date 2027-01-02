import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import build_telegram as tg


OFFICIAL = "149.154.160.0/20\n91.105.192.0/23\n185.76.151.0/24\n2a0a:f280::/32"
DOMAINS = "\n".join("DOMAIN-SUFFIX," + host for host in (
    "telegram.org", "t.me", "telegram-cdn.org", "fragment.com", "ton.org", "toncenter.com",
))
GEOIP = "149.154.160.0/20\n95.161.64.0/20\n91.108.0.0/16"
REGISTRATION = """{
    "name": "TELEGRAM-NETWORK", "status": ["active"],
    "startAddress": "109.239.140.0", "endAddress": "109.239.140.255"
}"""


def supplement(*additional):
    rules = ("DOMAIN-SUFFIX,t.me", "DOMAIN-SUFFIX,telegram.org", *additional)
    return "\n".join(("# NAME: Telegram", f"# TOTAL: {len(rules)}", *rules))


class TelegramTests(unittest.TestCase):
    @patch.object(tg.merge, "local", new=lambda _: ["DOMAIN-SUFFIX,nicegram.cloud"])
    def test_scoped_merge(self):
        body = tg.build(OFFICIAL, DOMAINS + "\nDOMAIN,api.swiftgram.app", GEOIP, REGISTRATION,
                        supplement("DOMAIN-SUFFIX,mbrx.app", "DOMAIN,api.swiftgram.app"))
        rules = tg.lines(body)
        self.assertEqual(len(set(rules)), len(rules))
        self.assertTrue(body.startswith(f"# Rule Count: {len(rules)}\n"))
        self.assertEqual(set(rules), set(tg.lines(DOMAINS)) | {
            "IP-CIDR,149.154.160.0/20,no-resolve", "IP-CIDR,91.105.192.0/23,no-resolve",
            "IP-CIDR,185.76.151.0/24,no-resolve", "IP-CIDR6,2a0a:f280::/32,no-resolve",
            "IP-CIDR,95.161.64.0/20,no-resolve", "DOMAIN,api.swiftgram.app",
            "DOMAIN-SUFFIX,mbrx.app", "DOMAIN-SUFFIX,nicegram.cloud",
            "IP-CIDR,109.239.140.0/24,no-resolve",
        })

    @patch.object(tg.merge, "local", new=lambda _: ["DOMAIN-SUFFIX,legra.ph", "DOMAIN-SUFFIX,nicegram.me"])
    def test_supplement_adds_domains_only_and_local_rules_fill_gaps(self):
        extra = supplement(
            "DOMAIN,relay.example.org", "DOMAIN-SUFFIX,legra.ph", "DOMAIN,api.imem.app",
            "DOMAIN-KEYWORD,nicegram", "IP-ASN,62041,no-resolve", "IP-CIDR,91.108.0.0/16,no-resolve",
        )
        body = tg.build(OFFICIAL, DOMAINS, GEOIP, REGISTRATION, extra)
        before, added, local = body.rsplit("\n\n", 2)
        self.assertIn("# blackmatrix7 · Telegram · GPL v2", added)
        self.assertIn(tg.SUPPLEMENT, added)
        self.assertIn("DOMAIN-SUFFIX,t.me", tg.lines(before))
        self.assertEqual(set(tg.lines(added)), {
            "DOMAIN,relay.example.org", "DOMAIN-SUFFIX,legra.ph", "DOMAIN,api.imem.app",
        })
        self.assertEqual(tg.lines(local), ["DOMAIN-SUFFIX,nicegram.me"])

    def test_official_and_parent_rules_take_priority_over_duplicates(self):
        body = tg.build(OFFICIAL + "\n109.239.140.0/24", DOMAINS + "\nDOMAIN-SUFFIX,example.org",
                        GEOIP, REGISTRATION, supplement("DOMAIN,relay.example.org"))
        rules = tg.lines(body)
        self.assertEqual(rules.count("IP-CIDR,109.239.140.0/24,no-resolve"), 1)
        self.assertNotIn("DOMAIN,relay.example.org", rules)
        self.assertIn("DOMAIN-SUFFIX,example.org", rules)

    def test_exclusions_and_exact_api_hosts_survive_upstream_changes(self):
        domains = DOMAINS + "\nDOMAIN-SUFFIX,imem.app\nDOMAIN,old.nicegram.app"
        extra = supplement(
            "DOMAIN-SUFFIX,swiftgram.app", "DOMAIN-SUFFIX,api.imem.app",
            "DOMAIN-SUFFIX,nicegram.app", "DOMAIN-SUFFIX,telegramdownload.com",
            "DOMAIN,cdn.telegramdownload.com", "DOMAIN-SUFFIX,new-client.example.org",
        )
        body = tg.build(OFFICIAL, domains, GEOIP, REGISTRATION, extra)
        baseline = tg.build(OFFICIAL, DOMAINS, GEOIP, REGISTRATION, supplement())
        self.assertCountEqual(tg.lines(body), tg.lines(baseline) + ["DOMAIN-SUFFIX,new-client.example.org"])

    def test_bad_sources_leave_published_file_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Telegram.list"
            output.write_text("previous\n")
            for index, invalid in [
                (0, "149.154.160.0/20"), (0, OFFICIAL + "\n91.108.0.0/16"),
                (0, OFFICIAL + "\n2a0a:f280::/29"), (1, "DOMAIN-SUFFIX,t.me"),
                (1, DOMAINS + "\nDOMAIN-SUFFIX,org"), (1, DOMAINS + "\nDOMAIN,test.org,DIRECT"),
                (2, ""), (3, REGISTRATION.replace("TELEGRAM-NETWORK", "OTHER")),
                (3, REGISTRATION.replace("active", "inactive")),
                (3, REGISTRATION.replace("140.255", "141.255")), (3, "bad JSON"), (3, TimeoutError()),
                (4, supplement() + "\nDOMAIN,extra.example.org"), (4, TimeoutError()),
            ]:
                sources = [OFFICIAL, DOMAINS, GEOIP, REGISTRATION, supplement()]
                sources[index] = invalid
                with self.subTest(index=index, source=invalid), patch.object(tg, "OUTPUT", output), \
                        patch.object(tg, "download", side_effect=sources):
                    with self.assertRaises(TimeoutError if isinstance(invalid, TimeoutError) else ValueError):
                        tg.main()
                    self.assertEqual(output.read_text(), "previous\n")

    def test_only_content_changes_the_date(self):
        sources = [OFFICIAL, DOMAINS, GEOIP, REGISTRATION, supplement("DOMAIN,extra.example.org")]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Telegram.list"
            previous = "# Telegram\n# Modified: 2020-01-01\n" + tg.build(*sources)
            output.write_text(previous)
            with patch.object(tg, "OUTPUT", output), patch.object(tg, "download", side_effect=sources) as download:
                tg.main()
                download.assert_called_with(tg.SUPPLEMENT)
            self.assertEqual(output.read_text(), previous)
