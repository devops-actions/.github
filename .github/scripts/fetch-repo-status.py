#!/usr/bin/env python3
"""
Fetch the latest release, unreleased commits, runtime and code quality ratings for
each repo in scope.json via the GitHub REST API.
Saves results to ossf-reporting/repo-status.json.

GitHub has no API for the code quality rating itself, so it is derived from the open
findings with GitHub's published criteria (the worst severity decides the rating):
https://docs.github.com/en/code-security/code-quality/reference/metrics-and-ratings
Findings in the generated dist folder are left out.

Values that cannot be fetched keep their previous value from the output file.
"""

import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.github.com"
EXCLUDED_FOLDERS = ("dist/",)
# Worst severity first
RATINGS = (("error", "Poor"), ("warning", "Fair"), ("note", "Good"))


def api_get(url, token):
    """Return the parsed response body and the URL of the next page, if any."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "devops-actions-scorecard-monitor",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        match = re.search(r'<([^>]+)>;\s*rel="next"', resp.headers.get("Link") or "")
        return json.loads(resp.read()), match.group(1) if match else None


def fetch_release(repo, token):
    """Latest release with the number of commits on the default branch since then."""
    try:
        release, _ = api_get(f"{API}/repos/{repo}/releases/latest", token)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None  # no releases yet
        raise
    tag = release["tag_name"]
    compare, _ = api_get(f"{API}/repos/{repo}/compare/{tag}...HEAD", token)
    return {
        "tag": tag,
        "date": release["published_at"][:10],
        "commits_since": compare["ahead_by"],
    }


def fetch_runtime(repo, token):
    """The runs.using value from the action definition."""
    for name in ("action.yml", "action.yaml"):
        try:
            data, _ = api_get(f"{API}/repos/{repo}/contents/{name}", token)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            raise
        content = base64.b64decode(data["content"]).decode("utf-8")
        match = re.search(r"^\s+using:\s*['\"]?([\w-]+)", content, re.MULTILINE)
        return match.group(1) if match else None
    return None


def rate(findings, category):
    severities = {
        f["rule"]["severity"]
        for f in findings
        if f["rule"]["category"] == category
        and not f["location"]["path"].startswith(EXCLUDED_FOLDERS)
    }
    for severity, rating in RATINGS:
        if severity in severities:
            return rating
    return "Excellent"


def fetch_quality(repo, token):
    """Maintainability and reliability ratings, or None if code quality is not enabled."""
    findings = []
    url = f"{API}/repos/{repo}/code-quality/findings?state=open&per_page=100"
    try:
        while url:
            page, url = api_get(url, token)
            findings.extend(page)
    except urllib.error.HTTPError as e:
        if e.code == 403 and b"not enabled" in e.read():
            return None
        raise
    return {
        "maintainability": rate(findings, "maintainability"),
        "reliability": rate(findings, "reliability"),
        "checked": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def fetch_status(scope, previous):
    token = os.environ.get("GITHUB_TOKEN")
    # Reading findings of other repos can need more access than the default workflow token has
    quality_token = os.environ.get("CODE_QUALITY_TOKEN") or token
    fetchers = (
        ("release", fetch_release, token),
        ("runtime", fetch_runtime, token),
        ("quality", fetch_quality, quality_token),
    )

    status = {}
    for org, config in scope.get("github.com", {}).items():
        for name in config.get("included", []):
            repo = f"{org}/{name}"
            status[repo] = {}
            for key, fetch, fetch_token in fetchers:
                try:
                    status[repo][key] = fetch(repo, fetch_token)
                except Exception as e:
                    print(f"::warning::Keeping the previous {key} of {repo}: {e}")
                    status[repo][key] = previous.get(repo, {}).get(key)
            print(f"  {repo}: {status[repo]}")
    return status


def main():
    reporting = Path(__file__).parent.parent.parent / "ossf-reporting"
    scope_path = reporting / "scope.json"
    output_path = reporting / "repo-status.json"

    if not scope_path.exists():
        print(f"Error: scope.json not found at {scope_path}")
        sys.exit(1)

    scope = json.loads(scope_path.read_text(encoding="utf-8"))
    previous = {}
    if output_path.exists():
        previous = json.loads(output_path.read_text(encoding="utf-8"))

    status = fetch_status(scope, previous)
    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(status, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"\nRepo status saved to {output_path}")


if __name__ == "__main__":
    main()
