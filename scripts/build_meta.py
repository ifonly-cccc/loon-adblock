"""Build Meta from V2Fly, ipverse and reviewed Loon supplements."""

import json
import re
from datetime import datetime, timezone
from io import BytesIO
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

if __package__:
    from . import rule_merge as merge
else:
    import rule_merge as merge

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
SUPPLEMENT = merge.source_url("Facebook")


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
    return [f"{kind},{host}" for kind, host in rules]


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


def build(archive, routes, facebook):
    primary = domain_rules(archive)
    prefixes = [network_rule(net) for asn in NETWORKS for net in announced_networks(asn, routes[asn])]
    extra = merge.supplement("Facebook", facebook)
    domains, announced, supplement, fallback = merge.combine(
        "Meta", primary, prefixes, extra, merge.local("Meta")
    )
    count = sum(map(len, (domains, announced, supplement, fallback)))
    print(f"Meta {count} rules, blackmatrix7 {len(supplement)}, local {len(fallback)}")
    return "\n".join([
        f"# Rule Count: {count}",
        "# ifonly-cccc · https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        "", "# V2Fly · Meta · MIT", f"# {META}",
        *license_lines(V2FLY_LICENSE),
        "", *domains,
        "", "# blackmatrix7 · Facebook · GPL v2 · 补充域名", f"# {SUPPLEMENT}",
        *[s for s in supplement if s.startswith("DOMAIN")],
        "", "# 本地补充 · rules/overrides/Meta.json",
        *[s for s in fallback if s.startswith("DOMAIN")],
        "", "# ipverse · Meta · CC0 1.0",
        *[f"# {IPVERSE.format(asn)}" for asn in NETWORKS], *announced,
        "", "# blackmatrix7 · Facebook · GPL v2 · WhatsApp 历史兼容地址，当前用途待核实",
        *[s for s in supplement if s.startswith("IP-")],
        "", "# 本地补充 · 上游未覆盖的地址",
        "# WhatsApp 历史网段及 Conners Hua 的 WhatsApp 清单",
        *license_lines(CONNERS_LICENSE),
        *[s for s in fallback if s.startswith("IP-")], "",
    ])


def main():
    archive = download(V2FLY)
    routes = {asn: download(IPVERSE.format(asn)) for asn in NETWORKS}
    body = build(archive, routes, download(SUPPLEMENT).decode("utf-8-sig"))
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Meta\n# Modified: .*\n", "", previous) == body:
        print("Meta.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Meta\n# Modified: {date}\n{body}", encoding="utf-8")
    print(f"Meta.list: {len(lines(body))} rules")


if __name__ == "__main__":
    main()
