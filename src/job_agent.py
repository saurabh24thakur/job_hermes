"""CLI tools used by Hermes to run the end-to-end job-hunting workflow."""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone

try:
    from .job_sources import DEFAULT_LOCATIONS, DEFAULT_ROLES, fetch_jobs
    from .sheets_client import SheetsClient, append_jobs, deduplicate_jobs
    from .resume_tailor import tailor_job
except ImportError:
    from job_sources import DEFAULT_LOCATIONS, DEFAULT_ROLES, fetch_jobs
    from sheets_client import SheetsClient, append_jobs, deduplicate_jobs
    from resume_tailor import tailor_job


def match_score(job: dict, resume_text: str = "") -> int:
    terms = set(" ".join([job.get("role", ""), job.get("description", "")]).lower().replace("/", " ").split())
    resume_terms = set(resume_text.lower().replace("/", " ").split())
    if not terms:
        return 0
    overlap = sum(1 for term in terms if term in resume_terms)
    return min(100, round(overlap / max(12, len(terms) * 0.25) * 100))


def append_sheet_rows(jobs: list[dict], resume_text: str = "", tailors: list[dict] | None = None):
    tailor_by_url = {
        str(item.get("job", {}).get("url", "")).strip(): item
        for item in (tailors or [])
    }
    rows = []
    for job in jobs:
        score = match_score(job, resume_text)
        tailored = tailor_by_url.get(str(job.get("url", "")).strip(), {})
        resume_link = tailored.get("drive_url") or tailored.get("pdf") or ""
        rows.append([
            datetime.now(timezone.utc).date().isoformat(),
            job.get("company", "Unknown"), job.get("role", ""), job.get("location", ""),
            score, job.get("url", ""), resume_link, "New",
        ])
    if rows:
        append_jobs(rows)
    return rows


def run_workflow(max_jobs: int = 5, dry_run: bool = False, roles=None, locations=None):
    roles = roles or DEFAULT_ROLES
    locations = locations or DEFAULT_LOCATIONS
    jobs = fetch_jobs(roles, locations)[:max_jobs * 4]

    if dry_run or not os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON") or not os.environ.get("GOOGLE_SHEET_ID"):
        fresh = jobs[:max_jobs]
        return {"dry_run": True, "jobs": fresh, "processed": len(fresh), "sheet_updated": False}

    client = SheetsClient()
    existing = client.existing_urls()
    fresh = deduplicate_jobs(jobs, existing)[:max_jobs]

    resume_text = ""
    try:
        resume_text = open("resume/base_resume.md", "r", encoding="utf-8").read()
    except OSError:
        pass

    tailors = []
    tailoring_errors = []
    for job in fresh:
        try:
            result = tailor_job(job)
            tailors.append({"job": job, **result})
        except Exception as exc:
            tailoring_errors.append({
                "job_url": job.get("url", ""),
                "error": str(exc),
            })

    rows = append_sheet_rows(fresh, resume_text, tailors)
    return {
        "dry_run": False,
        "jobs": fresh,
        "tailored": tailors,
        "tailoring_errors": tailoring_errors,
        "processed": len(fresh),
        "sheet_updated": True,
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="Hermes job-hunting CLI")
    sub = parser.add_subparsers(dest="command", required=False)

    sub.add_parser("fetch")
    d = sub.add_parser("deduplicate")
    d.add_argument("--existing-url", action="append", default=[])
    d.add_argument("--jobs-json", required=True)
    t = sub.add_parser("tailor")
    t.add_argument("--job-json", required=True)
    s = sub.add_parser("append")
    s.add_argument("--jobs-json", required=True)
    r = sub.add_parser("run")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--max-jobs", type=int, default=5)

    # Direct verification form: python src/job_agent.py --dry-run
    parser.add_argument("--dry-run", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--max-jobs", type=int, default=5, help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.command == "fetch":
        output = fetch_jobs()
    elif args.command == "deduplicate":
        output = deduplicate_jobs(json.loads(args.jobs_json), set(args.existing_url))
    elif args.command == "tailor":
        output = tailor_job(json.loads(args.job_json))
    elif args.command == "append":
        output = append_sheet_rows(json.loads(args.jobs_json))
    else:
        output = run_workflow(args.max_jobs, args.dry_run)

    print(json.dumps(output, indent=2, default=str))


if __name__ == "__main__":
    main()
