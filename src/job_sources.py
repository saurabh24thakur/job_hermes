"""Fetch public job listings from free APIs and RSS-style feeds."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

REMOTEOK = "https://remoteok.com/api"
ARBEITNOW = "https://www.arbeitnow.com/api/job-board-api"
REMOTIVE = "https://remotive.com/api/remote-jobs"

DEFAULT_ROLES = ["Python Backend Developer", "AI/ML Engineer"]
DEFAULT_LOCATIONS = ["Remote", "India", "Bengaluru", "Bangalore", "Noida", "Gurugram", "Gurgaon"]


def _get_json(url: str, timeout: int = 20):
    req = Request(url, headers={"User-Agent": "hermes-job-hunter/1.0"})
    with urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_remoteok() -> list[dict]:
    data = _get_json(REMOTEOK)
    jobs = []
    for item in data[1:] if isinstance(data, list) and data else []:
        if not isinstance(item, dict):
            continue
        jobs.append({
            "company": item.get("company") or "Unknown",
            "role": item.get("position") or "",
            "location": item.get("location") or "Remote",
            "url": item.get("url") or "",
            "description": item.get("description") or "",
            "date": item.get("date") or datetime.now(timezone.utc).date().isoformat(),
            "source": "RemoteOK",
        })
    return jobs


def fetch_arbeitnow() -> list[dict]:
    data = _get_json(ARBEITNOW)
    jobs = []
    for item in (data or {}).get("data", []):
        jobs.append({
            "company": item.get("company_name") or "Unknown",
            "role": item.get("title") or "",
            "location": item.get("location") or "Remote",
            "url": item.get("url") or "",
            "description": item.get("description") or "",
            "date": item.get("created_at") or datetime.now(timezone.utc).date().isoformat(),
            "source": "Arbeitnow",
        })
    return jobs


def fetch_remotive(search: str = "python") -> list[dict]:
    url = REMOTIVE + "?" + urlencode({"category": "software-dev", "limit": 100})
    data = _get_json(url)
    jobs = []
    for item in (data or {}).get("jobs", []):
        jobs.append({
            "company": item.get("company_name") or "Unknown",
            "role": item.get("title") or "",
            "location": item.get("candidate_required_location") or "Remote",
            "url": item.get("url") or "",
            "description": item.get("description") or "",
            "date": item.get("publication_date") or datetime.now(timezone.utc).date().isoformat(),
            "source": "Remotive",
        })
    return jobs


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def filter_jobs(jobs: list[dict], roles: list[str], locations: list[str]) -> list[dict]:
    """Keep jobs matching at least one role and at least one location."""
    role_terms = [normalize_text(r) for r in roles]
    location_terms = [normalize_text(x) for x in locations]
    filtered = []
    for job in jobs:
        haystack_role = normalize_text(f"{job.get('role', '')} {job.get('description', '')}")
        haystack_location = normalize_text(f"{job.get('location', '')} {job.get('description', '')}")
        role_match = any(term in haystack_role for term in role_terms if term)
        location_match = any(term in haystack_location for term in location_terms if term)
        if role_match and location_match:
            filtered.append(job)
    return filtered


def fetch_jobs(roles: list[str] | None = None, locations: list[str] | None = None) -> list[dict]:
    roles = roles or DEFAULT_ROLES
    locations = locations or DEFAULT_LOCATIONS
    jobs = []
    for fetcher in (fetch_remoteok, fetch_arbeitnow, fetch_remotive):
        try:
            jobs.extend(fetcher())
        except Exception as exc:
            print(json.dumps({"warning": f"{fetcher.__name__} failed", "error": str(exc)}))
    unique = {}
    for job in jobs:
        url = (job.get("url") or "").strip()
        if url:
            unique[url] = job
    return filter_jobs(list(unique.values()), roles, locations)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--roles", nargs="*", default=DEFAULT_ROLES)
    parser.add_argument("--locations", nargs="*", default=DEFAULT_LOCATIONS)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    found = fetch_jobs(args.roles, args.locations)
    print(json.dumps(found, indent=2 if args.json else None))
