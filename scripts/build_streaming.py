"""Publish attributed YouTube, Media Intl and TikTok rules in Streaming.list."""

import re
from datetime import datetime, timezone
from ipaddress import ip_network
from pathlib import Path
from urllib.request import urlopen

OUTPUT = Path(__file__).resolve().parents[1] / "rules" / "Streaming.list"
YOUTUBE = "https://raw.githubusercontent.com/Loon0x00/LoonLiteRules/main/proxy/YouTube.list"
MEDIA = "https://raw.githubusercontent.com/elianokk/ruleset/main/Loon/Media%20Intl.lsr"
TIKTOK = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/classical/tiktok.list"
LABEL = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"


def valid_rule(line, *, domains_only=False):
    kind, value, *options = line.split(",")
    if domains_only and (kind not in ("DOMAIN", "DOMAIN-SUFFIX") or "." not in value):
        return False
    if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
        # Media Intl includes brand TLDs such as .hbo and .youtube.
        return not options and re.fullmatch(rf"{LABEL}(?:\.{LABEL})*", value)
    if kind == "USER-AGENT":
        return not options and "youtube" in value.lower() and re.fullmatch(r"[A-Za-z0-9.*_-]+", value)
    if kind in ("IP-CIDR", "IP-CIDR6"):
        network = ip_network(value)
        version = 4 if kind == "IP-CIDR" else 6
        return (network.version == version and network.prefixlen > 0
                and options == ["no-resolve"])
    return line == "DOMAIN-KEYWORD,youtube"


def download(url, count_key, required):
    with urlopen(url, timeout=30) as response:
        lines = response.read().decode("utf-8-sig").splitlines()
    rules = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    if count_key:
        count = next((int(s.split(":")[1]) for s in lines if s.startswith(count_key)), None)
        if len(rules) != count:
            raise ValueError(f"Missing or incorrect rule count: {url}")
    if not required.issubset(rules):
        raise ValueError(f"Incomplete streaming list: {url}")
    for line in rules:
        if not valid_rule(line, domains_only=url == TIKTOK):
            raise ValueError(f"Unsupported rule from {url}: {line!r}")
    return list(dict.fromkeys(rules))


def tiktok_additions(existing, tiktok):
    # Only compact the supplement. Never change the earlier sections' order or scope.
    suffixes = {line.split(",")[1].lower() for line in existing + tiktok
                if line.startswith("DOMAIN-SUFFIX,")}
    seen = {line.lower() for line in existing}
    for rule in tiktok:
        key = rule.lower()
        kind, host = key.split(",")
        if key in seen or (kind == "domain" and host in suffixes):
            continue
        labels = host.split(".")
        if not any(".".join(labels[i:]) in suffixes for i in range(1, len(labels))):
            seen.add(key)
            yield rule


def main():
    youtube = download(YOUTUBE, "# TOTAL:", {
        "DOMAIN-SUFFIX,youtube.com", "DOMAIN-SUFFIX,googlevideo.com", "DOMAIN-SUFFIX,ytimg.com",
    })
    media = download(MEDIA, "# Rule Count:", {
        "DOMAIN-SUFFIX,netflix.com", "DOMAIN-SUFFIX,disneyplus.com", "DOMAIN-SUFFIX,primevideo.com",
    })
    # MetaCubeX classical lists have no rule count header.
    tiktok = download(TIKTOK, None, {
        "DOMAIN-SUFFIX,tiktok.com", "DOMAIN-SUFFIX,tiktokcdn.com",
        "DOMAIN-SUFFIX,tiktokv.com", "DOMAIN-SUFFIX,ttlivecdn.com",
    })
    seen = set(youtube)
    extra = [rule for rule in media if rule not in seen]
    supplement = list(tiktok_additions(youtube + extra, tiktok))
    count = len(youtube) + len(extra) + len(supplement)
    print(f"YouTube {len(youtube)}, Media Intl {len(media)}, "
          f"TikTok {len(tiktok)} (+{len(supplement)}), Streaming {count}")
    body = "\n".join([
        f"# Rule Count: {count}",
        "# ifonly-cccc 汇集三份规则，TikTok 仅补充未覆盖的域名。各段保留原许可。",
        "# https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        "",
        "# YouTube · blackmatrix7/ios_rule_script · GPL v2",
        f"# {YOUTUBE}",
        *youtube,
        "",
        "# Media Intl · elianokk/ruleset · GPL-3.0-only",
        f"# {MEDIA}",
        *extra,
        "",
        "# TikTok · MetaCubeX/meta-rules-dat · GPL v3 · v2fly/domain-list-community · MIT",
        f"# {TIKTOK}",
        *supplement,
        "",
    ])
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Streaming\n# Modified: .*\n", "", previous) == body:
        print("Streaming.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Streaming\n# Modified: {date}\n{body}", encoding="utf-8")


if __name__ == "__main__":
    main()
