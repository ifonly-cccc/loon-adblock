"""Build the standalone Loon Telegram subscription from public sources."""

import re
from datetime import datetime, timezone
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen

OUTPUT = Path(__file__).resolve().parents[1] / "rules" / "Telegram.list"
OFFICIAL = "https://core.telegram.org/resources/cidr.txt"
META = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo"
DOMAINS = f"{META}/geosite/classical/telegram.list"
GEOIP = f"{META}/geoip/telegram.list"
LEGACY = "https://raw.githubusercontent.com/Loon0x00/LoonLiteRules/main/proxy/Telegram.list"
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"

# Keep only reviewed additions. Never import a whole ASN or the old /16.
COMPAT = {
    "DOMAIN,api.imem.app",
    "DOMAIN,api.swiftgram.app",
    "DOMAIN-SUFFIX,legra.ph",
    "DOMAIN-SUFFIX,mbrx.app",
    "IP-CIDR,109.239.140.0/24,no-resolve",
}


def download(url):
    with urlopen(url, timeout=30) as response:
        return response.read().decode("utf-8-sig")


def lines(text):
    return [s for s in map(str.strip, text.splitlines()) if s and not s.startswith("#")]


def official_rules(text):
    networks = {ip_network(s) for s in lines(text)}
    # Catch truncated responses and accidental broad aggregates before publishing.
    if not {ip_network("149.154.160.0/20"), ip_network("2a0a:f280::/32")} <= networks:
        raise ValueError("Missing Telegram IPv4 or IPv6 core block")
    for net in sorted(networks, key=lambda n: (n.version, n)):
        if not net.is_global or net.prefixlen < (20 if net.version == 4 else 32):
            raise ValueError(f"Review unexpected Telegram prefix: {net}")
        kind = "IP-CIDR" if net.version == 4 else "IP-CIDR6"
        yield f"{kind},{net},no-resolve"


def domain_rules(text):
    rules = list(dict.fromkeys(lines(text)))
    required = {"DOMAIN-SUFFIX,t.me", "DOMAIN-SUFFIX,telegram.org", "DOMAIN-SUFFIX,telegram-cdn.org"}
    if not required.issubset(rules):
        raise ValueError("Incomplete Telegram domain list")
    for rule in rules:
        if not re.fullmatch(rf"DOMAIN(?:-SUFFIX)?,{LABEL}(?:\.{LABEL})+", rule):
            raise ValueError(f"Unexpected Telegram domain rule: {rule!r}")
    return rules


def compatibility_rules(text):
    rules = lines(text)
    count = re.search(r"^# TOTAL: (\d+)\s*$", text, re.MULTILINE)
    if not count or int(count[1]) != len(rules):
        raise ValueError("Missing or incorrect LoonLiteRules count")
    for rule in rules:
        if rule in COMPAT:
            yield rule
        elif rule == "DOMAIN-KEYWORD,nicegram":
            yield "DOMAIN-SUFFIX,nicegram.app"
            yield "DOMAIN-SUFFIX,nicegram.me"


def build(official, domains, geoip, legacy):
    cidrs = list(official_rules(official))
    sites = domain_rules(domains)
    # This network used to match AS62041. Do not import GeoIP's larger aggregates.
    meta_ips = set(lines(geoip))
    if "149.154.160.0/20" not in meta_ips:
        raise ValueError("Incomplete Telegram GeoIP list")
    if "95.161.64.0/20" in meta_ips:
        sites.append("IP-CIDR,95.161.64.0/20,no-resolve")
    compat = list(compatibility_rules(legacy))
    body = []
    seen = set()
    for title, source, rules in [
        ("Telegram · 官方网段", f"# {OFFICIAL}", cidrs),
        ("MetaCubeX · Telegram · GPL v3 · V2Fly MIT", f"# {DOMAINS}\n# {GEOIP}", sites),
        ("LoonLiteRules · blackmatrix7 · GPL v2 · 兼容规则", f"# {LEGACY}", compat),
    ]:
        body.extend(["", f"# {title}", source])
        for rule in rules:
            if rule not in seen:
                seen.add(rule)
                body.append(rule)
    print(f"Telegram official {len(cidrs)}, MetaCubeX {len(sites)}, "
          f"compatibility {len(compat)}, total {len(seen)}")
    return "\n".join([
        f"# Rule Count: {len(seen)}",
        "# ifonly-cccc 按来源分段，兼容段仅保留选定条目并收窄 Nicegram 匹配。",
        "# https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        *body, "",
    ])


def main():
    body = build(download(OFFICIAL), download(DOMAINS), download(GEOIP), download(LEGACY))
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Telegram\n# Modified: .*\n", "", previous) == body:
        print("Telegram.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Telegram\n# Modified: {date}\n{body}", encoding="utf-8")


if __name__ == "__main__":
    main()
