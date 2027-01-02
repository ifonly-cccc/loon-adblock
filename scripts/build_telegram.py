"""Build the standalone Loon Telegram subscription from public sources."""

import json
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
RIPE = "https://rdap.db.ripe.net/ip/109.239.140.0"
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"

# Keep Telegraph's editor, Nicegram's site and services, and client compatibility domains.
SITES = ("legra.ph", "nicegram.me", "nicegram.cloud", "mbrx.app")
CLIENT_APIS = ("api.imem.app", "api.swiftgram.app")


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


def client_rules(sites):
    suffixes = [line.split(",")[1] for line in sites if line.startswith("DOMAIN-SUFFIX,")]
    for host in SITES + CLIENT_APIS:
        if not any(host == suffix or host.endswith("." + suffix) for suffix in suffixes):
            kind = "DOMAIN" if host in CLIENT_APIS else "DOMAIN-SUFFIX"
            yield f"{kind},{host}"


def build(official, domains, geoip, registration):
    cidrs = list(official_rules(official))
    sites = domain_rules(domains)
    # This network used to match AS62041. Do not import GeoIP's larger aggregates.
    meta_ips = set(lines(geoip))
    if "149.154.160.0/20" not in meta_ips:
        raise ValueError("Incomplete Telegram GeoIP list")
    if "95.161.64.0/20" in meta_ips:
        sites.append("IP-CIDR,95.161.64.0/20,no-resolve")
    extra = list(client_rules(sites))
    body = []
    seen = set()
    for title, source, rules in [
        ("Telegram · 官方网段", f"# {OFFICIAL}", cidrs),
        ("MetaCubeX · Telegram · GPL v3 · V2Fly MIT", f"# {DOMAINS}\n# {GEOIP}", sites),
        ("RIPE · Telegram Messenger", f"# {RIPE}", [registered_network(registration)]),
        ("Telegraph · Nicegram · iMe · Swiftgram", "# ifonly-cccc · 客户端补充", extra),
    ]:
        body.extend(["", f"# {title}", source])
        for rule in rules:
            if rule not in seen:
                seen.add(rule)
                body.append(rule)
    print(f"Telegram official {len(cidrs)}, MetaCubeX {len(sites)}, RIPE 1, clients {len(extra)}, total {len(seen)}")
    return "\n".join([
        f"# Rule Count: {len(seen)}",
        "# ifonly-cccc 按来源分段，第三方客户端仅匹配选定域名。",
        "# https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        *body, "",
    ])


def main():
    body = build(download(OFFICIAL), download(DOMAINS), download(GEOIP), download(RIPE))
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Telegram\n# Modified: .*\n", "", previous) == body:
        print("Telegram.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Telegram\n# Modified: {date}\n{body}", encoding="utf-8")


if __name__ == "__main__":
    main()
