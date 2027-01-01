"""Build two independent Loon subscriptions with macOS app path matches."""

import re
from datetime import datetime, timezone
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen

RULES = Path(__file__).resolve().parents[1] / "rules"
SOURCES = {
    "AI": "https://raw.githubusercontent.com/VPSDance/ai-proxy-rules/main/rules/loon/global.list",
    "Douyin": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/classical/douyin.list",
}
REQUIRED = {
    "AI": {"chatgpt.com", "openai.com", "claude.ai", "gemini.google.com", "antigravity.google", "zed.dev"},
    "Douyin": {"douyin.com", "douyinvod.com", "douyinpic.com", "douyincdn.com", "iesdouyin.com"},
}
LABEL = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
APP_BUNDLE = r"[^/,*?\[\]]+\.app"
DIRECTORY = re.compile(rf"PROCESS-NAME,/Applications/{APP_BUNDLE}/")
# Loon treats a trailing '/' as a literal directory. Both '*' belong outside the bundle name.
APP_PATH = re.compile(rf"PROCESS-NAME,/\*/{APP_BUNDLE}/\*")


def download(url):
    with urlopen(url, timeout=30) as response:
        return response.read().decode("utf-8-sig")


def lines(text):
    return [s for s in map(str.strip, text.splitlines()) if s and not s.startswith("#")]


def check_rule(name, rule):
    if re.fullmatch(rf"DOMAIN(?:-SUFFIX)?,{LABEL}(?:\.{LABEL})+", rule):
        return
    if name == "AI":
        if re.fullmatch(r"DOMAIN-KEYWORD,[\w.-]+|IP-ASN,[1-9][0-9]*,no-resolve", rule):
            return
        if (re.fullmatch(r"PROCESS-NAME,[\w. +()-]+", rule)
                or DIRECTORY.fullmatch(rule) or APP_PATH.fullmatch(rule)):
            return
        match = re.fullmatch(r"(IP-CIDR6?),([^,]+),no-resolve", rule)
        if match:
            net = ip_network(match[2])
            if net.prefixlen and net.version == (6 if match[1] == "IP-CIDR6" else 4):
                return
    raise ValueError(f"Unexpected {name} rule: {rule!r}")


def build(name, upstream, additions):
    source = list(dict.fromkeys(lines(upstream)))
    for rule in source:
        check_rule(name, rule)
    required = {f"DOMAIN-SUFFIX,{host}" for host in REQUIRED[name]}
    if not required.issubset(source):
        raise ValueError(f"Incomplete {name} source: {sorted(required.difference(source))}")
    apps = list(dict.fromkeys(lines(additions)))
    if not apps or not all(APP_PATH.fullmatch(rule) for rule in apps):
        raise ValueError(f"Expected macOS app paths of the form /*/Name.app/* for {name}")

    # Preserve upstream order within each group. iOS skips the process section.
    network = [rule for rule in source if not rule.startswith("PROCESS-NAME,")]
    processes = [rule for rule in source if rule.startswith("PROCESS-NAME,") and rule not in apps]
    license_file = "VPSDance-MIT.txt" if name == "AI" else "v2fly-MIT.txt"
    license_text = (RULES / "licenses" / license_file).read_text(encoding="utf-8")
    attribution = "VPSDance · MIT" if name == "AI" else "MetaCubeX · GPL v3 · V2Fly MIT"
    count = len(network) + len(processes) + len(apps)
    return "\n".join([
        f"# Rule Count: {count}",
        f"# {attribution}",
        f"# {SOURCES[name]}",
        "# https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        *[("# " + line).rstrip() for line in license_text.splitlines()],
        "", "# Network", *network,
        "", "# macOS · PROCESS-NAME", *processes,
        f"# ifonly-cccc · rules/macos/{name}.list", *apps, "",
    ])


def main():
    outputs = {}
    for name, url in SOURCES.items():
        additions = (RULES / "macos" / f"{name}.list").read_text(encoding="utf-8")
        outputs[name] = build(name, download(url), additions)

    for name, body in outputs.items():
        path = RULES / f"{name}.list"
        previous = path.read_text(encoding="utf-8") if path.exists() else ""
        if re.sub(rf"^# {name}\n# Modified: .*\n", "", previous) == body:
            print(f"{name}.list unchanged")
            continue
        date = datetime.now(timezone.utc).date()
        path.write_text(f"# {name}\n# Modified: {date}\n{body}", encoding="utf-8")
        print(f"{path.name}: {len(lines(body))} rules")


if __name__ == "__main__":
    main()
