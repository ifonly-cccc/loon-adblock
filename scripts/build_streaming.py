"""Publish attributed YouTube, Media Intl and TikTok rules in Streaming.list."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from . import rule_merge as merge
else:
    import rule_merge as merge

OUTPUT = Path(__file__).resolve().parents[1] / "rules" / "Streaming.list"
GEOSITE = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/classical"
YOUTUBE = f"{GEOSITE}/youtube.list"
YOUTUBE_SUPPLEMENT = merge.source_url("YouTube")
MEDIA = "https://raw.githubusercontent.com/elianokk/ruleset/main/Loon/Media%20Intl.lsr"
TIKTOK = f"{GEOSITE}/tiktok.list"
GOOGLE_PREFIXES = "https://raw.githubusercontent.com/ipverse/as-ip-blocks/master/as/15169/aggregated.json"
# Only the YOUTUBE-TB allocations registered to YouTube LLC, never all of AS15169.
YOUTUBE_BLOCKS = {
    "ipv4": ("172.110.32.0/21", "216.73.80.0/20"),
    "ipv6": ("2620:120:e000::/40",),
}
LABEL = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
BRAND_TLDS = {YOUTUBE: {"youtube"}, MEDIA: {"hbo", "imdb", "nico", "youtube"}}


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
    for rule in rules:
        kind, _, host = rule.partition(",")
        if kind == "DOMAIN-SUFFIX" and host in BRAND_TLDS.get(url, ()):
            continue
        if kind not in ("DOMAIN", "DOMAIN-SUFFIX") or not re.fullmatch(rf"{LABEL}(?:\.{LABEL})+", host):
            raise ValueError(f"Unsupported domain rule from {url}: {rule!r}")
    return rules


def youtube_networks():
    with urlopen(GOOGLE_PREFIXES, timeout=30) as response:
        data = json.load(response)
    if data["asn"] != 15169:
        raise ValueError("Unexpected AS for YouTube networks")
    rules = []
    for family, blocks in YOUTUBE_BLOCKS.items():
        if not set(blocks).issubset(data["prefixes"][family]):
            raise ValueError(f"Review changed YouTube {family} allocations")
        kind = "IP-CIDR" if family == "ipv4" else "IP-CIDR6"
        rules.extend(f"{kind},{block},no-resolve" for block in blocks)
    return rules


def main():
    youtube = download(YOUTUBE, None, {
        "DOMAIN-SUFFIX,youtube.com", "DOMAIN-SUFFIX,googlevideo.com", "DOMAIN-SUFFIX,ytimg.com",
        "DOMAIN,youtubei.googleapis.com", "DOMAIN,yt3.googleusercontent.com",
    })
    media = download(MEDIA, "# Rule Count:", {
        "DOMAIN-SUFFIX,netflix.com", "DOMAIN-SUFFIX,disneyplus.com", "DOMAIN-SUFFIX,primevideo.com",
    })
    tiktok = download(TIKTOK, None, {
        "DOMAIN-SUFFIX,tiktok.com", "DOMAIN-SUFFIX,tiktokcdn.com",
        "DOMAIN-SUFFIX,tiktokv.com", "DOMAIN-SUFFIX,ttlivecdn.com",
    })
    with urlopen(YOUTUBE_SUPPLEMENT, timeout=30) as response:
        supplement = merge.supplement("YouTube", response.read().decode("utf-8-sig"))
    groups = merge.combine("Streaming", youtube, media, tiktok, youtube_networks(),
                           supplement, merge.local("Streaming"))
    youtube, media, tiktok, networks, supplement, local = groups
    count = sum(map(len, groups))
    print(f"YouTube {len(youtube)} domains, {len(networks)} networks, "
          f"{len(supplement)} supplemental domains, {len(local)} local rules, "
          f"Media Intl {len(media)}, TikTok {len(tiktok)}, Streaming {count}")
    body = "\n".join([
        f"# Rule Count: {count}",
        "# ifonly-cccc 按域名覆盖范围去重。各段保留原许可。",
        "# https://github.com/ifonly-cccc/loon-adblock/tree/main/rules/licenses",
        "",
        "# YouTube · MetaCubeX/meta-rules-dat · GPL v3 · v2fly/domain-list-community · MIT",
        f"# {YOUTUBE}",
        *youtube,
        "",
        "# blackmatrix7 · YouTube · GPL v2 · 补充域名",
        f"# {YOUTUBE_SUPPLEMENT}",
        *supplement,
        "",
        "# YouTube · YOUTUBE-TB · ipverse/as-ip-blocks · CC0 1.0",
        f"# {GOOGLE_PREFIXES}",
        *networks,
        "",
        "# 本地补充 · YouTube / YouTube Music · iOS",
        *local,
        "",
        "# Media Intl · elianokk/ruleset · GPL-3.0-only",
        f"# {MEDIA}",
        *media,
        "",
        "# TikTok · MetaCubeX/meta-rules-dat · GPL v3 · v2fly/domain-list-community · MIT",
        f"# {TIKTOK}",
        *tiktok,
        "",
    ])
    previous = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
    if re.sub(r"^# Streaming\n# Modified: .*\n", "", previous) == body:
        print("Streaming.list unchanged")
        return
    date = datetime.now(timezone.utc).date()
    OUTPUT.write_text(f"# Streaming\n# Modified: {date}\n{body}", encoding="utf-8")
    print(f"{OUTPUT.name}: {count} rules")


if __name__ == "__main__":
    main()
