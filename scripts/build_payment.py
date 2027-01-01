"""Build the Loon Payment subscription from local additions and Payments Intl."""

import re
from datetime import datetime, timezone
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen

RULES = Path(__file__).resolve().parents[1] / "rules"
UPSTREAM = "https://raw.githubusercontent.com/elianokk/ruleset/main/Loon/Payments%20Intl.lsr"
EXCLUDED = {"alipayplus.com", "alipaymo.com"}
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"


def parse(text, *, upstream):
    rules = []
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        kind, value, *options = (field.strip() for field in line.split(","))
        value = value.lower()
        if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
            valid = not options and re.fullmatch(rf"{LABEL}(?:\.{LABEL})+", value)
        elif kind in ("IP-CIDR", "IP-CIDR6"):
            network = ip_network(value)
            version = 4 if kind == "IP-CIDR" else 6
            valid = (network.version == version and network.prefixlen > 0
                     and options == ["no-resolve"])
            value = str(network)
        else:
            # A new upstream keyword could redirect unrelated sites.
            valid = not upstream and kind == "DOMAIN-KEYWORD" and value == "paypal" and not options
        if not valid:
            raise ValueError(f"Unexpected payment rule at line {number}: {line!r}")
        rules.append((kind, value, *options))

    if upstream:
        count = re.search(r"^# Rule Count: (\d+)$", text, re.MULTILINE)
        if not count or int(count[1]) != len(rules):
            raise ValueError("Payments Intl download incomplete or count missing")
        if ("DOMAIN-SUFFIX", "stripe.com") not in rules:
            raise ValueError("Missing Stripe rule required ahead of AI")
    elif ("DOMAIN-KEYWORD", "paypal") not in rules:
        raise ValueError("Missing local PayPal keyword")
    return rules


def merge(local, remote):
    # Keep local rules first, retaining the original order and IP options.
    rules = dict.fromkeys(local + remote)
    suffixes = {r[1] for r in rules if r[0] == "DOMAIN-SUFFIX"}
    keywords = {r[1] for r in rules if r[0] == "DOMAIN-KEYWORD"}
    for rule in rules:
        kind, value = rule[:2]
        if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
            labels = value.split(".")
            parents = {".".join(labels[i:]) for i in range(1, len(labels))}
            if value in EXCLUDED or parents & EXCLUDED:
                continue
            if any(keyword in value for keyword in keywords):
                continue
            if parents & suffixes or (kind == "DOMAIN" and value in suffixes):
                continue
        yield ",".join(rule)


def main():
    local = parse((RULES / "PayPal-ApplePay.list").read_text(encoding="utf-8"), upstream=False)
    with urlopen(UPSTREAM, timeout=30) as response:
        remote = parse(response.read().decode("utf-8-sig").replace("\r\n", "\n"), upstream=True)
    lines = list(merge(local, remote))
    output = RULES / "Payment.list"
    header = f"""# 由 GitHub Actions 生成，请在 rules/PayPal-ApplePay.list 中维护补充规则。
# 来源 elianokk/ruleset · {UPSTREAM}
# ifonly-cccc 合并本地规则、去重并排除 alipayplus.com 和 alipaymo.com。
# SPDX-License-Identifier: GPL-3.0-only
# https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses
# Rule Count: {len(lines)}
"""
    body = header + "\n" + "\n".join(lines) + "\n"
    previous = output.read_text(encoding="utf-8") if output.exists() else ""
    print(f"Local {len(local)}, Payments Intl {len(remote)}, merged {len(lines)}")
    # The timestamp records a rule change, not every scheduled check.
    if re.sub(r"^# Payment\n# Modified: .*\n", "", previous) == body:
        print("Payment.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    output.write_text(f"# Payment\n# Modified: {date}\n{body}", encoding="utf-8")


if __name__ == "__main__":
    main()
