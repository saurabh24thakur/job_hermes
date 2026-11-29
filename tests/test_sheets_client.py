from src.sheets_client import deduplicate_jobs
import src.job_agent as job_agent


def test_deduplicate_removes_existing_and_repeated_urls():
    existing = {"https://example.com/old"}
    jobs = [
        {"url": "https://example.com/old"},
        {"url": "https://example.com/new"},
        {"url": "https://example.com/new"},
        {"url": ""},
    ]
    assert deduplicate_jobs(jobs, existing) == [{"url": "https://example.com/new"}]


def test_append_rows_include_tailored_resume_link(monkeypatch):
    captured = {}

    def fake_append_jobs(rows):
        captured["rows"] = rows

    monkeypatch.setattr(job_agent, "append_jobs", fake_append_jobs)
    job = {"company": "Example", "role": "Python Developer", "location": "Remote", "url": "https://example.com/job"}
    tailors = [{"job": job, "pdf": "output/resumes/Example.pdf", "drive_url": "https://drive.example/resume"}]

    rows = job_agent.append_sheet_rows([job], "Python", tailors)

    assert rows[0][6] == "https://drive.example/resume"
    assert captured["rows"] == rows
