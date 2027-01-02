"""Build the standalone Loon Telegram subscription from public sources."""

import json
import re
from datetime import datetime, timezone
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from . import rule_merge as merge
else:
    import rule_merge as merge

OUTPUT = Path(__file__).resolve().parents[1] / "rules" / "Telegram.list"
OFFICIAL = "https://core.telegram.org/resources/cidr.txt"
META = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo"
DOMAINS = f"{META}/geosite/classical/telegram.list"
GEOIP = f"{META}/geoip/telegram.list"
RIPE = "https://rdap.db.ripe.net/ip/109.239.140.0"
SUPPLEMENT = merge.source_url("Telegram")
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"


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


def registered_network(text):
    # The origin AS is shared. Limit the supplement to Telegram's RIPE assignment.
    record = json.loads(text)
    net = ip_network("109.239.140.0/24")
    if (record.get("name") != "TELEGRAM-NETWORK" or "active" not in record.get("status", [])
            or record.get("startAddress") != str(net.network_address)
            or record.get("endAddress") != str(net.broadcast_address)):
        raise ValueError("Review changed Telegram network assignment")
    return f"IP-CIDR,{net},no-resolve"


def build(official, domains, geoip, registration, supplement):
    cidrs = list(official_rules(official))
    sites = domain_rules(domains)
    # This network used to match AS62041. Do not import GeoIP's larger aggregates.
    meta_ips = set(lines(geoip))
    if "149.154.160.0/20" not in meta_ips:
        raise ValueError("Incomplete Telegram GeoIP list")
    if "95.161.64.0/20" in meta_ips:
        sites.append("IP-CIDR,95.161.64.0/20,no-resolve")
    # Only service domains from the supplemental list can extend the main sources.
    groups = merge.combine(
        "Telegram", cidrs, sites, [registered_network(registration)],
        merge.supplement("Telegram", supplement), merge.local("Telegram"),
    )
    cidrs, sites, registered, added, local = groups
    count = sum(map(len, groups))
    print(f"Telegram {count} rules, blackmatrix7 {len(added)}, local {len(local)}")
    return "\n".join([
        f"# Rule Count: {count}",
        "# ifonly-cccc 按来源分段，第三方客户端仅匹配选定域名。",
        "# https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        "", "# Telegram · 官方网段", f"# {OFFICIAL}", *cidrs,
        "", "# MetaCubeX · Telegram · GPL v3 · V2Fly MIT", f"# {DOMAINS}", f"# {GEOIP}", *sites,
        "", "# RIPE · Telegram Messenger", f"# {RIPE}", *registered,
        "", "# blackmatrix7 · Telegram · GPL v2 · 补充域名", f"# {SUPPLEMENT}", *added,
        "", "# 本地补充 · rules/overrides/Telegram.json", *local, "",
    ])


def main():
    body = build(download(OFFICIAL), download(DOMAINS), download(GEOIP), download(RIPE), download(SUPPLEMENT))
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Telegram\n# Modified: .*\n", "", previous) == body:
        print("Telegram.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Telegram\n# Modified: {date}\n{body}", encoding="utf-8")


if __name__ == "__main__":
    main()
