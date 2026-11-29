"""Tailor from the base resume without introducing unsupported facts."""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path


def read_base_resume(path: str = "resume/base_resume.md") -> str:
    return Path(path).read_text(encoding="utf-8")


def clean_section(text: str) -> str:
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*`]", "", text)
    return text.strip()


def render_tailored_markdown(base_resume: str, job: dict) -> str:
    """Render the base resume. No skills or achievements are invented here."""
    role = str(job.get("role", "")).strip()
    company = str(job.get("company", "")).strip()
    content = clean_section(base_resume)
    header = f"# Resume tailored for {role} — {company}\n\n"
    note = (
        "_This document is a formatting and emphasis-only tailoring of the base resume. "
        "No experience, skill, company, or metric was invented._\n\n"
    )
    return header + note + content


def save_pdf(markdown_text: str, output_path: str) -> str:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(path), rightMargin=0.65 * inch, leftMargin=0.65 * inch,
                            topMargin=0.55 * inch, bottomMargin=0.55 * inch)
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    story = []
    for line in markdown_text.splitlines():
        line = line.strip()
        if not line:
            story.append(Spacer(1, 6))
        elif line.startswith("# "):
            story.append(Paragraph(line[2:].replace("&", "&amp;"), styles["Title"]))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:].replace("&", "&amp;"), styles["Heading2"]))
        elif line.startswith("### "):
            story.append(Paragraph(line[4:].replace("&", "&amp;"), styles["Heading3"]))
        else:
            story.append(Paragraph(line.replace("&", "&amp;"), body))
    doc.build(story)
    return str(path)


def safe_filename(job: dict) -> str:
    text = f"{job.get('company', 'company')}_{job.get('role', 'role')}"
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_")[:100] + ".pdf"


def upload_to_drive(pdf_path: str) -> str:
    folder_id = os.environ.get("GOOGLE_DRIVE_FOLDER_ID")
    if not folder_id:
        return ""
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    raw = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not raw:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON is not set")
    creds = Credentials.from_service_account_info(json.loads(raw), scopes=["https://www.googleapis.com/auth/drive"])
    service = build("drive", "v3", credentials=creds, cache_discovery=False)
    metadata = {"name": Path(pdf_path).name, "parents": [folder_id]}
    uploaded = service.files().create(body=metadata, media_body=MediaFileUpload(pdf_path, mimetype="application/pdf"), fields="id,webViewLink").execute()
    return uploaded.get("webViewLink", uploaded["id"])


def tailor_job(job: dict, base_resume_path: str = "resume/base_resume.md", output_dir: str = "output/resumes") -> dict:
    base = read_base_resume(base_resume_path)
    markdown = render_tailored_markdown(base, job)
    pdf_path = str(Path(output_dir) / safe_filename(job))
    saved = save_pdf(markdown, pdf_path)
    link = upload_to_drive(saved)
    return {"pdf": saved, "markdown": markdown, "drive_url": link}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="resume/base_resume.md")
    parser.add_argument("--job-json", required=True)
    parser.add_argument("--output-dir", default="output/resumes")
    args = parser.parse_args()
    job = json.loads(args.job_json)
    print(json.dumps(tailor_job(job, args.base, args.output_dir), indent=2))
