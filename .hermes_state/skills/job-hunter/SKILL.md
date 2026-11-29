---
name: job-hunter
description: Find, deduplicate, tailor, PDF, and track up to five relevant jobs each run.
---

# Job Hunter

Execute the workflow by running repository-local Python tools. Never perform sheet or Drive writes in a dry run.

## Inputs

- Target roles: Python Backend Developer, AI/ML Engineer
- Locations: Remote, India, Bengaluru, Bangalore, Noida, Gurugram, Gurgaon
- Maximum jobs: 5
- Base resume: `resume/base_resume.md`
- Sheet ID and credentials come from environment variables.

## End-to-end procedure

1. Run `python src/job_agent.py run --max-jobs 5`.
2. If the sheet credentials are unavailable, stop after reporting the CLI dry-run result and do not retry writes.
3. For each returned job, read `resume/base_resume.md`.
4. Tailoring is allowed to rephrase, reorder, and highlight only facts that already exist in the base resume.
5. Never invent employers, dates, degrees, skills, metrics, projects, or achievements.
6. Run tailoring and PDF creation through `python src/job_agent.py tailor --job-json '<JSON>'` rather than hand-writing a resume.
7. Verify output PDFs exist under `output/resumes/`.
8. Append a maximum of five deduplicated jobs to Google Sheets. Set Status to `New`.
9. Update Hermes memory with: run date, jobs found, jobs deduplicated, PDFs created, sheet rows appended, and any source failures.
10. Do not commit `.env`, credentials, tokens, or secret values.

## Match score

Use a 0–100 compatibility estimate based only on overlap between the job description and facts in `resume/base_resume.md`. Report uncertainty instead of inventing missing qualifications.

## Failure handling

Continue with remaining public sources if one feed fails. Skip a job rather than creating an unsupported resume. Preserve partial progress in memory.
