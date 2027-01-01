import tempfile
import unittest
from fnmatch import fnmatchcase
from pathlib import Path
from shutil import copytree
from unittest.mock import patch

from scripts import build_app_rules as ar


AI = """# AI
DOMAIN-SUFFIX,chatgpt.com
PROCESS-NAME,ChatGPT
DOMAIN-SUFFIX,openai.com
DOMAIN-SUFFIX,claude.ai
DOMAIN-SUFFIX,gemini.google.com
DOMAIN-SUFFIX,antigravity.google
DOMAIN,antigravity.googleapis.com
DOMAIN-KEYWORD,openai
IP-CIDR,160.79.104.0/21,no-resolve
IP-CIDR6,2607:6bc0::/32,no-resolve
IP-ASN,399358,no-resolve
DOMAIN-SUFFIX,zed.dev"""
DOUYIN = """DOMAIN-SUFFIX,douyin.com
DOMAIN-SUFFIX,douyinvod.com
DOMAIN-SUFFIX,douyinpic.com
DOMAIN-SUFFIX,douyincdn.com
DOMAIN-SUFFIX,iesdouyin.com"""


class AppRulesTests(unittest.TestCase):
    def test_mac_and_ios(self):
        app_paths = {}
        for name, source, apps in [
            ("AI", AI, ["ChatGPT", "Gemini", "Antigravity", "Muse"]),
            ("Douyin", DOUYIN, ["抖音"]),
        ]:
            with self.subTest(name=name):
                extra = (ar.RULES / "macos" / f"{name}.list").read_text(encoding="utf-8")
                paths = [f"PROCESS-NAME,/*/{app}.app/*" for app in apps]
                self.assertTrue(set(paths).issubset(ar.lines(extra)))
                app_paths[name] = set(ar.lines(extra))
                upstream = ar.lines(source)
                ios = [line for line in upstream if not line.startswith("PROCESS-NAME,")]
                processes = [line for line in upstream if line.startswith("PROCESS-NAME,")]
                body = ar.build(name, source + "\n" + upstream[0], extra + "\n" + paths[0])
                self.assertEqual(ar.lines(body), ios + processes + ar.lines(extra))
                self.assertTrue(body.startswith(f"# Rule Count: {len(ar.lines(body))}\n"))
                self.assertIn("Permission is hereby granted", body)
        self.assertTrue(app_paths["AI"].isdisjoint(app_paths["Douyin"]))

    def test_bundle_paths_match_moved_apps_but_not_lookalikes(self):
        for name in ar.SOURCES:
            file = ar.RULES / "macos" / f"{name}.list"
            for rule in ar.lines(file.read_text(encoding="utf-8")):
                with self.subTest(rule=rule):
                    pattern = rule.split(",")[1]
                    bundle = pattern.split("/")[2]
                    main = f"Contents/MacOS/{Path(bundle).stem}"
                    helper = "Contents/Frameworks/Helper.app/Contents/MacOS/Helper"
                    for folder in ["/Applications", "/Users/example/Applications", "/Volumes/Apps/AI"]:
                        self.assertTrue(fnmatchcase(f"{folder}/{bundle}/{main}", pattern))
                        self.assertTrue(fnmatchcase(f"{folder}/{bundle}/{helper}", pattern))
                    self.assertFalse(fnmatchcase(f"/Applications/Other{bundle}/{main}", pattern))
                    self.assertFalse(fnmatchcase(f"/Applications/{bundle}.bak/{main}", pattern))

    def test_upstream_adds_the_same_path(self):
        app = "PROCESS-NAME,/*/Gemini.app/*"
        legacy = "PROCESS-NAME,/Applications/Claude.app/"
        rules = ar.lines(ar.build("AI", AI + "\n" + app + "\n" + legacy, app))
        self.assertEqual(rules.count(app), 1)
        self.assertEqual(rules[-2:], [legacy, app])

    def test_reject_unscoped_or_invalid_input(self):
        app = "PROCESS-NAME,/*/抖音.app/*"
        for extra in ["", "PROCESS-NAME,node", "PROCESS-NAME,/Applications/",
                      "PROCESS-NAME,/Applications/*.app/", "PROCESS-NAME,/Applications/抖音.app/",
                      "PROCESS-NAME,/*/抖音.app/", "PROCESS-NAME,/*/*.app/*", "PROCESS-NAME,/*/抖?.app/*",
                      "PROCESS-NAME,/*/[抖]音.app/*", "PROCESS-NAME,/*/Other/抖音.app/*", app + ",DIRECT"]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                ar.build("Douyin", DOUYIN, extra)
        for rule in ["DOMAIN-SUFFIX,com", "DOMAIN,x.example,DIRECT", "FINAL,REJECT",
                     "PROCESS-NAME,*", "IP-CIDR,0.0.0.0/0,no-resolve", "IP-CIDR6,1.1.1.1/32,no-resolve"]:
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                ar.build("AI", AI + "\n" + rule, "PROCESS-NAME,/*/Gemini.app/*")
        with self.assertRaises(ValueError):
            ar.build("Douyin", DOUYIN + "\nPROCESS-NAME,ChatGPT", app)

    def test_failed_download_or_incomplete_source_keeps_previous_lists(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            for directory in ("macos", "licenses"):
                copytree(ar.RULES / directory, out / directory)
            with patch.object(ar, "RULES", out):
                with patch.object(ar, "download", side_effect=[AI, DOUYIN]):
                    ar.main()
                for path in out.glob("*.list"):
                    data = path.read_text().splitlines()
                    data[1] = "# Modified: 2020-01-01"
                    path.write_text("\n".join(data) + "\n")
                before = {p: p.read_bytes() for p in out.glob("*.list")}
                self.assertEqual(len(before), 2)
                with patch.object(ar, "download", side_effect=[AI, DOUYIN]):
                    ar.main()
                for invalid in ["DOMAIN-SUFFIX,douyin.com", TimeoutError()]:
                    with patch.object(ar, "download", side_effect=[AI + "\nDOMAIN,new.example", invalid]), \
                            self.assertRaises((ValueError, TimeoutError)):
                        ar.main()
                self.assertEqual({p: p.read_bytes() for p in before}, before)


if __name__ == "__main__":
    unittest.main()
