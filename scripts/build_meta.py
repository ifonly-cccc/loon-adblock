"""Build the Loon Meta subscription from V2Fly domains and ipverse BGP prefixes."""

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


def network_rules(asn, data):
    record = json.loads(data)
    if record["asn"] != asn or record["metadata"]["handle"] != NETWORKS[asn]:
        raise ValueError(f"Unexpected origin for AS{asn}")
    for version, kind, shortest in [(4, "IP-CIDR", 14), (6, "IP-CIDR6", 32)]:
        prefixes = record["prefixes"][f"ipv{version}"]
        if not prefixes:
            raise ValueError(f"No IPv{version} routes for AS{asn}")
        for prefix in prefixes:
            net = ip_network(prefix)
            if net.version != version or not net.is_global or net.prefixlen < shortest:
                raise ValueError(f"Review unexpected AS{asn} prefix: {prefix}")
            yield f"{kind},{net},no-resolve"


def build(archive, routes):
    domains = list(domain_rules(archive))
    ips = list(dict.fromkeys(rule for asn in NETWORKS for rule in network_rules(asn, routes[asn])))
    license_text = V2FLY_LICENSE.read_text(encoding="utf-8")
    return "\n".join([
        f"# Rule Count: {len(domains) + len(ips)}",
        "# ifonly-cccc · https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        "", "# V2Fly · Meta · MIT", f"# {META}",
        *[("# " + line).rstrip() for line in license_text.splitlines()],
        "", *domains,
        "", "# ipverse · Meta · CC0 1.0",
        *[f"# {IPVERSE.format(asn)}" for asn in NETWORKS], *ips, "",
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
