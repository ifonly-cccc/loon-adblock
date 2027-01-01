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
LEGACY = """# TOTAL: 7
DOMAIN,api.swiftgram.app
DOMAIN-SUFFIX,telegramdownload.com
DOMAIN-KEYWORD,nicegram
IP-ASN,211157,no-resolve
IP-CIDR,91.108.0.0/16,no-resolve
IP-CIDR,5.28.192.0/18,no-resolve
IP-CIDR6,2a0a:f280::/29,no-resolve
"""


class TelegramTests(unittest.TestCase):
    def test_scoped_merge(self):
        body = tg.build(OFFICIAL, DOMAINS + "\nDOMAIN,api.swiftgram.app", GEOIP, LEGACY)
        rules = tg.lines(body)
        self.assertEqual(len(set(rules)), len(rules))
        self.assertTrue(body.startswith(f"# Rule Count: {len(rules)}\n"))
        self.assertEqual(set(rules), set(tg.lines(DOMAINS)) | {
            "IP-CIDR,149.154.160.0/20,no-resolve", "IP-CIDR,91.105.192.0/23,no-resolve",
            "IP-CIDR,185.76.151.0/24,no-resolve", "IP-CIDR6,2a0a:f280::/32,no-resolve",
            "IP-CIDR,95.161.64.0/20,no-resolve", "DOMAIN,api.swiftgram.app",
            "DOMAIN-SUFFIX,nicegram.app", "DOMAIN-SUFFIX,nicegram.me",
        })

    def test_bad_sources_leave_published_file_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Telegram.list"
            output.write_text("previous\n")
            for index, invalid in [
                (0, "149.154.160.0/20"), (0, OFFICIAL + "\n91.108.0.0/16"),
                (0, OFFICIAL + "\n2a0a:f280::/29"), (1, "DOMAIN-SUFFIX,t.me"),
                (1, DOMAINS + "\nDOMAIN-SUFFIX,org"), (1, DOMAINS + "\nDOMAIN,test.org,DIRECT"),
                (2, ""), (3, LEGACY.replace("TOTAL: 7", "TOTAL: 8")),
            ]:
                sources = [OFFICIAL, DOMAINS, GEOIP, LEGACY]
                sources[index] = invalid
                with self.subTest(index=index, source=invalid), patch.object(tg, "OUTPUT", output), \
                        patch.object(tg, "download", side_effect=sources):
                    with self.assertRaises(ValueError):
                        tg.main()
                    self.assertEqual(output.read_text(), "previous\n")

    def test_only_content_changes_the_date(self):
        sources = [OFFICIAL, DOMAINS, GEOIP, LEGACY]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Telegram.list"
            previous = "# Telegram\n# Modified: 2020-01-01\n" + tg.build(*sources)
            output.write_text(previous)
            with patch.object(tg, "OUTPUT", output), patch.object(tg, "download", side_effect=sources):
                tg.main()
            self.assertEqual(output.read_text(), previous)
