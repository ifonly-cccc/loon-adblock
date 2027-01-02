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


class TelegramTests(unittest.TestCase):
    def test_scoped_merge(self):
        body = tg.build(OFFICIAL, DOMAINS + "\nDOMAIN,api.swiftgram.app", GEOIP, REGISTRATION)
        rules = tg.lines(body)
        self.assertEqual(len(set(rules)), len(rules))
        self.assertTrue(body.startswith(f"# Rule Count: {len(rules)}\n"))
        self.assertEqual(set(rules), set(tg.lines(DOMAINS)) | {
            "IP-CIDR,149.154.160.0/20,no-resolve", "IP-CIDR,91.105.192.0/23,no-resolve",
            "IP-CIDR,185.76.151.0/24,no-resolve", "IP-CIDR6,2a0a:f280::/32,no-resolve",
            "IP-CIDR,95.161.64.0/20,no-resolve", "DOMAIN,api.swiftgram.app",
            "DOMAIN-SUFFIX,legra.ph", "DOMAIN-SUFFIX,mbrx.app", "DOMAIN,api.imem.app",
            "DOMAIN-SUFFIX,nicegram.cloud", "DOMAIN-SUFFIX,nicegram.me",
            "IP-CIDR,109.239.140.0/24,no-resolve",
        })

    def test_official_and_domain_sources_take_priority_over_additions(self):
        body = tg.build(OFFICIAL + "\n109.239.140.0/24", DOMAINS + "\nDOMAIN-SUFFIX,imem.app",
                        GEOIP, REGISTRATION)
        rules = tg.lines(body)
        self.assertEqual(rules.count("IP-CIDR,109.239.140.0/24,no-resolve"), 1)
        self.assertNotIn("DOMAIN,api.imem.app", rules)
        self.assertIn("DOMAIN-SUFFIX,imem.app", rules)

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
            ]:
                sources = [OFFICIAL, DOMAINS, GEOIP, REGISTRATION]
                sources[index] = invalid
                with self.subTest(index=index, source=invalid), patch.object(tg, "OUTPUT", output), \
                        patch.object(tg, "download", side_effect=sources):
                    with self.assertRaises(TimeoutError if isinstance(invalid, TimeoutError) else ValueError):
                        tg.main()
                    self.assertEqual(output.read_text(), "previous\n")

    def test_only_content_changes_the_date(self):
        sources = [OFFICIAL, DOMAINS, GEOIP, REGISTRATION]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Telegram.list"
            previous = "# Telegram\n# Modified: 2020-01-01\n" + tg.build(*sources)
            output.write_text(previous)
            with patch.object(tg, "OUTPUT", output), patch.object(tg, "download", side_effect=sources):
                tg.main()
            self.assertEqual(output.read_text(), previous)
