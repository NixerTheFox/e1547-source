#!/usr/bin/env python3
"""Rebuild the e1547 app's `versions` list in e1547-source.json from the
upstream GitHub releases, so SideStore always sees the latest iOS build.

Usage: python3 scripts/update_source.py [path/to/e1547-source.json]
Set GITHUB_TOKEN to avoid API rate limits.
"""
import json
import os
import re
import sys
import urllib.request

UPSTREAM = os.environ.get("UPSTREAM_REPO", "clynamic/e1547")
BUNDLE_ID = "net.clynamic.e1547"
DEFAULT_MIN_OS = "14.0"
MAX_VERSIONS = int(os.environ.get("MAX_VERSIONS", "10"))


def fetch_releases():
    releases, page = [], 1
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "e1547-source-updater"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    while True:
        url = f"https://api.github.com/repos/{UPSTREAM}/releases?per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as r:
            batch = json.load(r)
        releases += batch
        if len(batch) < 100:
            return releases
        page += 1


def parse_tag(tag):
    """'21.2.1+109' -> ('21.2.1', '109'); 'v21.2.1' -> ('21.2.1', None)."""
    tag = tag.lstrip("vV")
    version, _, build = tag.partition("+")
    return version, (build or None)


def clean_notes(body):
    lines = []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        if line.strip().lower().startswith("**full changelog**"):
            continue
        line = re.sub(r"^#+\s*", "", line)          # "### Added" -> "Added"
        line = re.sub(r"^\s*[*+]\s+", "- ", line)   # normalise bullets
        lines.append(line.rstrip())
    return "\n".join(lines).strip()


def build_versions(releases, existing):
    min_os = {v["version"]: v.get("minOSVersion", DEFAULT_MIN_OS) for v in existing}
    versions = []
    for rel in releases:
        if rel.get("draft") or rel.get("prerelease"):
            continue
        ipa = next((a for a in rel.get("assets", []) if a["name"].lower().endswith(".ipa")), None)
        if not ipa:
            continue
        version, build = parse_tag(rel["tag_name"])
        entry = {
            "version": version,
            "date": rel.get("published_at") or rel.get("created_at"),
            "localizedDescription": clean_notes(rel.get("body")) or f"e1547 {version}",
            "downloadURL": ipa["browser_download_url"],
            "size": ipa["size"],
            "minOSVersion": min_os.get(version, DEFAULT_MIN_OS),
        }
        if build:
            entry = {"version": version, "buildVersion": build, **{k: v for k, v in entry.items() if k != "version"}}
        versions.append(entry)
    versions.sort(key=lambda v: v["date"], reverse=True)
    return versions[:MAX_VERSIONS]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "e1547-source.json")
    with open(path, encoding="utf-8") as f:
        source = json.load(f)

    app = next(a for a in source["apps"] if a["bundleIdentifier"] == BUNDLE_ID)
    versions = build_versions(fetch_releases(), app.get("versions", []))
    if not versions:
        sys.exit("No releases with an .ipa asset found; leaving the source untouched.")

    app["versions"] = versions
    # Legacy top-level fields for older AltStore/SideStore clients.
    latest = versions[0]
    app["version"] = latest["version"]
    app["versionDate"] = latest["date"]
    app["versionDescription"] = latest["localizedDescription"]
    app["downloadURL"] = latest["downloadURL"]
    app["size"] = latest["size"]

    with open(path, "w", encoding="utf-8") as f:
        json.dump(source, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"Latest: {latest['version']} ({latest.get('buildVersion', '-')}), {len(versions)} versions listed")


if __name__ == "__main__":
    main()
