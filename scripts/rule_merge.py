"""Apply repository overrides before deduplication, preserving source sections."""

import json
import re
from ipaddress import ip_network
from pathlib import Path

OVERRIDES = Path(__file__).resolve().parents[1] / "rules" / "overrides"
REQUIRED = {
    "Facebook": ("facebook.com", "instagram.com", "whatsapp.com"),
    "Telegram": ("t.me", "telegram.org"),
    "YouTube": ("youtube.com", "googlevideo.com"),
}
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
HOST = re.compile(rf"{LABEL}(?:\.{LABEL})+", re.IGNORECASE | re.ASCII)
CIDR = re.compile(r"(IP-CIDR6?),([^,]+/\d+),no-resolve")


def source_url(name):
    base = "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Loon"
    return f"{base}/{name}/{name}.list"


def _network(rule):
    match = CIDR.fullmatch(rule)
    if not match:
        raise ValueError("Invalid IP rule or missing no-resolve")
    net = ip_network(match[2])
    if net.version != (6 if match[1] == "IP-CIDR6" else 4):
        raise ValueError("Unexpected address family")
    return net


def _settings(name):
    data = json.loads((OVERRIDES / f"{name}.json").read_text(encoding="utf-8"))
    required = {"add", "exclude_suffixes", "exact_only", "exclude_cidrs"}
    if not required <= data.keys() <= required | {"exclude_roots"}:
        raise ValueError(f"Check override keys for {name}")
    for key, entries in data.items():
        if not isinstance(entries, list) or not all(isinstance(s, str) for s in entries):
            raise ValueError(f"Expected a list of strings for {name}.{key}")
        if key in {"exclude_suffixes", "exact_only", "exclude_roots"}:
            if not all(HOST.fullmatch(s) for s in entries):
                raise ValueError(f"Invalid domain for {name}.{key}")
            data[key] = {s.lower() for s in entries}
    return data


def local(name):
    rules = _settings(name)["add"]
    for rule in rules:
        kind, _, value = rule.partition(",")
        if kind in ("DOMAIN", "DOMAIN-SUFFIX") and HOST.fullmatch(value):
            continue
        if kind in ("IP-CIDR", "IP-CIDR6") and _network(rule).is_global:
            continue
        if name == "Streaming" and re.fullmatch(r"USER-AGENT,[a-zA-Z0-9.-]+/\*", rule):
            continue
        raise ValueError(f"Invalid local rule for {name}")
    return rules


def supplement(name, text):
    """Validate the full Loon file before selecting any incremental coverage."""
    rows = [s for s in map(str.strip, text.splitlines()) if s and not s.startswith("#")]
    total = re.search(r"^# TOTAL: (\d+)\s*$", text, re.MULTILINE)
    required = {f"DOMAIN-SUFFIX,{host}" for host in REQUIRED[name]}
    if (f"# NAME: {name}" not in text.splitlines() or not total
            or int(total[1]) != len(rows) or not required.issubset(rows)):
        raise ValueError(f"Incomplete or incorrect Loon source for {name}")
    # For third-party IPs only accept reviewed ranges. The main sources track live networks.
    approved = set(local("Meta")) if name == "Facebook" else set()
    selected = []
    for rule in rows:
        kind, _, value = rule.partition(",")
        if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
            if HOST.fullmatch(value) or (name == "YouTube" and rule == "DOMAIN-SUFFIX,youtube"):
                selected.append(rule)
                continue
        elif kind in ("IP-CIDR", "IP-CIDR6"):
            _network(rule)
            if rule in approved:
                selected.append(rule)
            continue
        elif re.fullmatch(r"IP-ASN,\d+,no-resolve|(?:DOMAIN-KEYWORD|USER-AGENT),[^,\s]+", rule):
            continue
        raise ValueError(f"Unexpected Loon rule format for {name}")
    return selected


def _domain(rule, settings):
    kind, host = rule.lower().split(",")
    roots = settings.get("exclude_roots", set())
    excluded = settings["exclude_suffixes"]
    exact = settings["exact_only"]
    # Exclude the whole subtree before narrowing any exceptions to a single host.
    if host in roots or any(host == x or host.endswith("." + x) for x in excluded):
        return None
    if host in exact:
        return f"DOMAIN,{host}"
    if any(host.endswith("." + x) for x in exact):
        return None
    # A broader suffix would silently reintroduce the excluded name.
    if kind == "domain-suffix" and any(x.endswith("." + host) for x in roots | excluded | exact):
        return None
    return rule


def _allowed_networks(net, excluded):
    parts = [net]
    for block in excluded:
        if block.version != net.version or not block.overlaps(net):
            continue
        remaining = []
        for part in parts:
            if not block.overlaps(part):
                remaining.append(part)
            elif block.subnet_of(part):
                remaining.extend(part.address_exclude(block))
        parts = remaining
    return sorted(parts)


def combine(name, *groups):
    """Filter every source, including local additions, then deduplicate by coverage."""
    settings = _settings(name)
    excluded = [ip_network(x) for x in settings["exclude_cidrs"]]
    filtered = []
    networks = {}
    suffixes = set()
    for group in groups:
        accepted = []
        for rule in group:
            if rule.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")):
                rule = _domain(rule, settings)
                if not rule:
                    continue
                if rule.startswith("DOMAIN-SUFFIX,"):
                    suffixes.add(rule.split(",")[1].lower())
            elif rule.startswith("IP-CIDR"):
                for net in _allowed_networks(_network(rule), excluded):
                    item = f"{rule.split(',')[0]},{net},no-resolve"
                    networks[item] = net
                    accepted.append(item)
                continue
            accepted.append(rule)
        filtered.append(accepted)

    seen = set()
    for group in filtered:
        unique = []
        for rule in group:
            key = rule.lower()
            if key in seen:
                continue
            seen.add(key)
            if rule in networks:
                net = networks[rule]
                if any(n.version == net.version and net != n and net.subnet_of(n)
                       for n in networks.values()):
                    continue
            elif rule.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")):
                kind, host = key.split(",")
                labels = host.split(".")
                start = 0 if kind == "domain" else 1
                if any(".".join(labels[i:]) in suffixes for i in range(start, len(labels))):
                    continue
            unique.append(rule)
        group[:] = unique
    return filtered
