"""Build the standalone Loon Meta subscription from blackmatrix7 and V2Fly."""

import re
from datetime import datetime, timezone
from io import BytesIO
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

OUTPUT = Path(__file__).resolve().parents[1] / "rules" / "Meta.list"
V2FLY_LICENSE = OUTPUT.parent / "licenses" / "v2fly-MIT.txt"
LOON = "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Loon/Facebook/Facebook.list"
V2FLY = "https://github.com/v2fly/domain-list-community/archive/refs/heads/master.zip"
META = "https://github.com/v2fly/domain-list-community/blob/master/data/meta"
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST = rf"{LABEL}(?:\.{LABEL})+"
CORE = {"facebook.com", "fbcdn.net", "instagram.com", "meta.com", "whatsapp.com"}
KEYWORDS = {"DOMAIN-KEYWORD,facebook", "DOMAIN-KEYWORD,fbcdn"}
ASN = "IP-ASN,32934,no-resolve"


def download(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def lines(text):
    return [s for s in map(str.strip, text.splitlines()) if s and not s.startswith("#")]


def loon_rules(text):
    rules = lines(text)
    count = re.search(r"^# TOTAL: (\d+)\s*$", text, re.MULTILINE)
    required = {f"DOMAIN-SUFFIX,{host}" for host in CORE} | KEYWORDS | {
        ASN, "IP-CIDR,31.13.64.0/18,no-resolve",
    }
    if not count or int(count[1]) != len(rules) or not required.issubset(rules):
        raise ValueError("Incomplete Loon Facebook list")
    for rule in rules:
        if rule in KEYWORDS or rule == ASN or re.fullmatch(rf"DOMAIN(?:-SUFFIX)?,{HOST}", rule):
            continue
        match = re.fullmatch(r"IP-CIDR,([^,]+),no-resolve", rule)
        if match:
            net = ip_network(match[1])
            if net.version == 4 and net.is_global and net.prefixlen >= 17:
                continue
        raise ValueError(f"Unexpected Loon Facebook rule: {rule!r}")
    return list(dict.fromkeys(rules))


def v2fly_rules(archive):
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
                rules.append(f"{kind},{match[2]}")
    required = CORE | {"meta.ai", "muse.ai", "threads.net", "fb.watch", "messenger.com"}
    if not all(f"DOMAIN-SUFFIX,{host}" in rules for host in required):
        raise ValueError("Incomplete V2Fly Meta list")
    return rules


def build(loon_text, archive):
    base = loon_rules(loon_text)
    extra = v2fly_rules(archive)
    suffixes = {r.split(",")[1] for r in base + extra if r.startswith("DOMAIN-SUFFIX,")}
    seen = set(base)
    additions = []
    for rule in extra:
        kind, host = rule.split(",")
        labels = host.split(".")
        start = 0 if kind == "DOMAIN" else 1
        if rule in seen or any(".".join(labels[i:]) in suffixes for i in range(start, len(labels))):
            continue
        seen.add(rule)
        additions.append(rule)

    license_text = V2FLY_LICENSE.read_text(encoding="utf-8")
    return "\n".join([
        f"# Rule Count: {len(seen)}",
        "# ifonly-cccc · https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        "", "# blackmatrix7 · Facebook · GPL v2", f"# {LOON}", *base,
        "", "# V2Fly · Meta · MIT", f"# {META}",
        *[("# " + line).rstrip() for line in license_text.splitlines()],
        "", *additions, "",
    ])


def main():
    body = build(download(LOON).decode("utf-8-sig"), download(V2FLY))
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Meta\n# Modified: .*\n", "", previous) == body:
        print("Meta.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Meta\n# Modified: {date}\n{body}", encoding="utf-8")
    print(f"Meta.list: {len(lines(body))} rules")


if __name__ == "__main__":
    main()
