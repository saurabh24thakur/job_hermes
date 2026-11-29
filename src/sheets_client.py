"""Google Sheets and Drive integration for the job-hunting agent."""
from __future__ import annotations

import json
import os
from typing import Iterable

HEADERS = ["Date", "Company", "Role", "Location", "Match Score", "Job URL", "Tailored Resume", "Status"]


def _credentials():
    raw = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not raw:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON is not set")
    info = json.loads(raw)
    from google.oauth2.service_account import Credentials
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    return Credentials.from_service_account_info(info, scopes=scopes)


class SheetsClient:
    def __init__(self, sheet_id: str | None = None):
        self.sheet_id = sheet_id or os.environ.get("GOOGLE_SHEET_ID")
        if not self.sheet_id:
            raise RuntimeError("GOOGLE_SHEET_ID is not set")

    def open(self):
        import gspread
        return gspread.authorize(_credentials()).open_by_key(self.sheet_id)

    def ensure_headers(self, worksheet=None):
        if worksheet is None:
            worksheet = self.open().sheet1
        first_row = worksheet.row_values(1)
        if first_row:
            if first_row != HEADERS:
                worksheet.update("A1:H1", [HEADERS], value_input_option="RAW")
        else:
            worksheet.update("A1:H1", [HEADERS], value_input_option="RAW")
        return worksheet

    def existing_urls(self, worksheet=None) -> set[str]:
        worksheet = self.ensure_headers(worksheet)
        records = worksheet.get_all_records()
        urls = set()
        for row in records:
            url = str(row.get("Job URL", "")).strip()
            if url:
                urls.add(url)
        return urls


def deduplicate_jobs(jobs: Iterable[dict], existing_urls: set[str]) -> list[dict]:
    seen = set(existing_urls)
    fresh = []
    for job in jobs:
        url = str(job.get("url", "")).strip()
        if url and url not in seen:
            seen.add(url)
            fresh.append(job)
    return fresh


def append_jobs(rows: list[list], worksheet=None, sheet_id: str | None = None):
    client = SheetsClient(sheet_id)
    if worksheet is None:
        worksheet = client.ensure_headers(client.open().sheet1)
    else:
        worksheet = client.ensure_headers(worksheet)
    if rows:
        worksheet.append_rows(rows, value_input_option="USER_ENTERED")
