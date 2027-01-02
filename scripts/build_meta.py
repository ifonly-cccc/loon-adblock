"""Combine V2Fly domains, ipverse routes and selected historical WhatsApp addresses."""

import json
import re
from datetime import datetime, timezone
from io import BytesIO
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

OUTPUT = Path(__file__).resolve().parents[1] / "rules" / "Meta.list"
V2FLY_LICENSE = OUTPUT.parent / "licenses" / "v2fly-MIT.txt"
CONNERS_LICENSE = OUTPUT.parent / "licenses" / "ConnersHua-MIT.txt"
V2FLY = "https://github.com/v2fly/domain-list-community/archive/refs/heads/master.zip"
META = "https://github.com/v2fly/domain-list-community/blob/master/data/meta"
IPVERSE = "https://raw.githubusercontent.com/ipverse/as-ip-blocks/master/as/{}/aggregated.json"
# Public service and off-net delivery networks. Exclude the corporate network.
NETWORKS = {32934: "FACEBOOK", 63293: "FACEBOOK-OFFNET"}
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST = rf"{LABEL}(?:\.{LABEL})+"
CORE = {"facebook.com", "fbcdn.net", "instagram.com", "meta.com", "whatsapp.com",
        "meta.ai", "muse.ai", "threads.net", "fb.watch", "messenger.com"}
# Independently verified service domains and former projects. See rules/licenses/README.md.
EXTRA = ("fbaddins.com", "instagr.am", "whatsapp.biz")
INDEPENDENT = {"react.com", "reactjs.com", "reactjs.org", "parse.com"}
# Keep only the previously covered WhatsApp addresses pending reassessment.
# The original service lists and their dates are documented in rules/licenses/README.md.
WHATSAPP_COMPAT = (
    # SoftLayer. Keep 169.45.248.118 as a single address within the historical /27.
    "108.168.176.192/26", "108.168.177.0/27", "108.168.180.96/27",
    "108.168.254.65/32", "108.168.255.224/32", "108.168.255.227/32", "169.45.248.118/32",
    # EC2. Do not infer adjacent addresses from the provider's routing tables.
    "3.123.36.126/32", "35.157.215.84/32", "35.157.217.255/32", "52.58.209.134/32",
    "54.93.124.31/32", "54.162.243.80/32", "54.173.34.141/32", "54.235.23.242/32",
)


def download(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def lines(text):
    return [s for s in map(str.strip, text.splitlines()) if s and not s.startswith("#")]


def domain_rules(archive):
    # Read all included lists from the same revision, without extracting files.
    rules = []
    with ZipFile(BytesIO(archive)) as bundle:
        def entries(name):
            raw = bundle.read(f"domain-list-community-master/data/{name}")
            return lines(raw.decode("utf-8-sig"))

        for entry in entries("meta"):
            include = re.fullmatch(r"include:([a-z0-9-]+)", entry)
            for line in entries(include[1]) if include else [entry]:
                match = re.fullmatch(rf"(?:(full|domain):)?({HOST})(?:\s+@[\w-]+)*", line)
                if not match:
                    raise ValueError(f"Unexpected V2Fly Meta entry: {line!r}")
                kind = "DOMAIN" if match[1] == "full" else "DOMAIN-SUFFIX"
                rules.append((kind, match[2]))

    suffixes = {host for kind, host in rules if kind == "DOMAIN-SUFFIX"}
    if not CORE <= suffixes:
        raise ValueError(f"Incomplete V2Fly Meta list: {sorted(CORE - suffixes)}")
    rules.extend(("DOMAIN-SUFFIX", host) for host in EXTRA)
    suffixes.update(EXTRA)
    for kind, host in dict.fromkeys(rules):
        labels = host.split(".")
        parents = {".".join(labels[i:]) for i in range(1, len(labels))}
        if host in INDEPENDENT or parents & (INDEPENDENT | suffixes):
            continue
        if kind == "DOMAIN" and host in suffixes:
            continue
        yield f"{kind},{host}"


def announced_networks(asn, data):
    record = json.loads(data)
    if record["asn"] != asn or record["metadata"]["handle"] != NETWORKS[asn]:
        raise ValueError(f"Unexpected origin for AS{asn}")
    for version, shortest in [(4, 14), (6, 32)]:
        prefixes = record["prefixes"][f"ipv{version}"]
        if not prefixes:
            raise ValueError(f"No IPv{version} routes for AS{asn}")
        for prefix in prefixes:
            net = ip_network(prefix)
            if net.version != version or not net.is_global or net.prefixlen < shortest:
                raise ValueError(f"Review unexpected AS{asn} prefix: {prefix}")
            yield net


def network_rule(net):
    kind = "IP-CIDR" if net.version == 4 else "IP-CIDR6"
    return f"{kind},{net},no-resolve"


def license_lines(path):
    return [("# " + line).rstrip() for line in path.read_text(encoding="utf-8").splitlines()]


def build(archive, routes):
    domains = list(domain_rules(archive))
    announced = dict.fromkeys(net for asn in NETWORKS for net in announced_networks(asn, routes[asn]))
    ipv4 = [net for net in announced if net.version == 4]
    compat = [net for net in dict.fromkeys(map(ip_network, WHATSAPP_COMPAT))
              if not any(net.subnet_of(parent) for parent in ipv4)]
    return "\n".join([
        f"# Rule Count: {len(domains) + len(announced) + len(compat)}",
        "# ifonly-cccc · https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        "", "# V2Fly · Meta · MIT", f"# {META}",
        *license_lines(V2FLY_LICENSE),
        "", *domains,
        "", "# ipverse · Meta · CC0 1.0",
        *[f"# {IPVERSE.format(asn)}" for asn in NETWORKS], *map(network_rule, announced),
        "", "# WhatsApp · 历史兼容地址，当前用途待核实",
        "# 依据 WhatsApp 历史网段及 Conners Hua 的 WhatsApp 清单",
        *license_lines(CONNERS_LICENSE),
        "", *map(network_rule, compat), "",
    ])


def main():
    archive = download(V2FLY)
    body = build(archive, {asn: download(IPVERSE.format(asn)) for asn in NETWORKS})
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Meta\n# Modified: .*\n", "", previous) == body:
        print("Meta.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Meta\n# Modified: {date}\n{body}", encoding="utf-8")
    print(f"Meta.list: {len(lines(body))} rules")


if __name__ == "__main__":
    main()
