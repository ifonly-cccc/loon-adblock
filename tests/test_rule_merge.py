import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import rule_merge as merge


class MergeTests(unittest.TestCase):
    def test_editing_local_file_is_enough_to_override_an_upstream(self):
        policy = {"add": ["DOMAIN,old.example.org", "DOMAIN,keep.example.org"],
                  "exclude_suffixes": ["old.example.org"], "exact_only": [], "exclude_cidrs": []}
        with tempfile.TemporaryDirectory() as directory, patch.object(merge, "OVERRIDES", Path(directory)):
            path = Path(directory) / "Meta.json"
            path.write_text(json.dumps(policy))
            new = ["DOMAIN,old.example.org", "DOMAIN,new.example.org"]
            self.assertEqual(merge.combine("Meta", new, merge.local("Meta")),
                             [["DOMAIN,new.example.org"], ["DOMAIN,keep.example.org"]])
            policy["exclude_suffixes"].append("new.example.org")
            path.write_text(json.dumps(policy))
            self.assertEqual(merge.combine("Meta", new, merge.local("Meta")),
                             [[], ["DOMAIN,keep.example.org"]])
            policy["add"] = ["DOMAIN,old.example.org,DIRECT"]
            path.write_text(json.dumps(policy))
            with self.assertRaises(ValueError):
                merge.local("Meta")

    def test_supplement_integrity_before_filtering(self):
        header = "# NAME: Telegram\n# TOTAL: 3\nDOMAIN-SUFFIX,t.me\nDOMAIN-SUFFIX,telegram.org\n"
        for bad in ("", "DOMAIN-SUFFIX,com", "DOMAIN,test.example,DIRECT",
                    "IP-CIDR,2001:db8::/48,no-resolve", "IP-CIDR,192.0.2.0/24"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge.supplement("Telegram", header + bad)
        for bad in (header.replace("NAME: Telegram", "NAME: Facebook"), header.replace("t.me", "a.org")):
            with self.assertRaises(ValueError):
                merge.supplement("Telegram", bad + "DOMAIN-KEYWORD,nicegram")
        self.assertEqual(merge.supplement("Telegram", header + "DOMAIN-KEYWORD,nicegram"),
                         ["DOMAIN-SUFFIX,t.me", "DOMAIN-SUFFIX,telegram.org"])

    def test_all_sources_including_local_follow_exclusions_before_deduplication(self):
        main = ["DOMAIN,kept.example.org", "DOMAIN-SUFFIX,react.com", "DOMAIN,api.reactjs.org"]
        supplement = ["DOMAIN-SUFFIX,example.org", "DOMAIN-SUFFIX,sl-reverse.com",
                      "DOMAIN-SUFFIX,akamaihd.net", "DOMAIN,fbcdn-a.akamaihd.net"]
        local = ["DOMAIN,REACT.com", "DOMAIN,cdn.fbcdn-a.akamaihd.net", "DOMAIN,notreact.com"]
        self.assertEqual(merge.combine("Meta", main, supplement, local),
                         [[], ["DOMAIN-SUFFIX,example.org", "DOMAIN,fbcdn-a.akamaihd.net"],
                          ["DOMAIN,notreact.com"]])

    def test_net_exclusion_covers_splits_and_preserves_neighbors(self):
        nets = ["119.235.237.0/24", "119.235.236.0/23", "119.235.236.1/32", "108.177.8.0/21"]
        for prefix in nets:
            self.assertEqual(merge.combine("Meta", [f"IP-CIDR,{prefix},no-resolve"]), [[]])
        groups = merge.combine("Meta", ["IP-CIDR,119.235.236.0/22,no-resolve"],
                               ["IP-CIDR,119.235.238.12/32,no-resolve", "IP-CIDR6,2001:db8::/48,no-resolve"])
        self.assertEqual(groups, [["IP-CIDR,119.235.238.0/23,no-resolve"], ["IP-CIDR6,2001:db8::/48,no-resolve"]])

    def test_exclusion_wins_over_explicit_addition(self):
        overrides = dict(merge._settings("Meta"), exclude_cidrs=["192.0.2.1/32", "192.0.2.2/31"])
        with patch.object(merge, "_settings", return_value=overrides):
            self.assertEqual(merge.combine("Meta", ["IP-CIDR,192.0.2.0/30,no-resolve"],
                                           ["IP-CIDR,192.0.2.1/32,no-resolve"]),
                             [["IP-CIDR,192.0.2.0/32,no-resolve"], []])

    def test_exclusion_wins_over_exact_subdomain(self):
        overrides = dict(merge._settings("Telegram"), exclude_suffixes={"example.org"},
                         exact_only={"api.example.org"}, exclude_roots={"cdn.example.net"})
        with patch.object(merge, "_settings", return_value=overrides):
            self.assertEqual(merge.combine("Telegram", ["DOMAIN,api.example.org"],
                                           ["DOMAIN-SUFFIX,example.net", "DOMAIN,img.cdn.example.net"]),
                             [[], ["DOMAIN,img.cdn.example.net"]])
