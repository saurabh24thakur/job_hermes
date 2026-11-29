# Automated Hermes Job Hunter

A $0/month, scheduled job-hunting system that uses Nous Hermes Agent, public job feeds, Google Sheets, and Google Drive.

## What it does

- Runs daily at 02:30 UTC, plus manual workflow dispatch.
- Fetches recent listings from RemoteOK, Arbeitnow, and Remotive.
- Filters by Python/AI-ML roles and Remote/India locations.
- Deduplicates against a Google Sheet.
- Tailors only facts in `resume/base_resume.md` and creates ATS-friendly PDFs.
- Persists Hermes memory and custom skills in `.hermes_state/`.
- Appends at most five new jobs per run.

## 1. Add your resume

Replace `resume/base_resume.md` with your factual resume. Do not add information you cannot verify: the tool and skill forbid fabricated employers, skills, dates, metrics, or achievements.

## 2. Create Google credentials

1. Open Google Cloud Console and create a project.
2. Enable **Google Sheets API** and **Google Drive API**.
3. Create a service account and download its JSON key.
4. Create a Google Sheet. Copy its ID from the URL.
5. Share the Sheet with the service account email as Editor.
6. Optionally create a Drive folder and share it with the service account email as Editor. Copy the folder ID.

## 3. Create OpenRouter credentials

Create an API key at OpenRouter. The workflow uses `z-ai/glm-5.2:free`, subject to OpenRouter's availability and free-tier limits. Hermes receives at most five jobs per run.

## 4. Add GitHub Secrets

In **Settings → Secrets and variables → Actions**, add:

| Secret | Required | Value |
|---|---:|---|
| `OPENROUTER_API_KEY` | Yes | OpenRouter API key |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | For writes | Entire downloaded service-account JSON |
| `GOOGLE_SHEET_ID` | For writes | Google Sheet ID |
| `GOOGLE_DRIVE_FOLDER_ID` | Optional | Drive folder ID |

## 5. Enable repository writes

In **Settings → Actions → General → Workflow permissions**, select **Read and write permissions** and enable **Allow GitHub Actions to create and approve pull requests** only if your organization policies require it.

The workflow's `permissions: contents: write` setting allows generated PDFs and Hermes state to be committed.

## 6. Install and run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python src/job_agent.py --dry-run
pytest
```

A real run requires environment variables:

```bash
export OPENROUTER_API_KEY='...'
export GOOGLE_SERVICE_ACCOUNT_JSON='{"type":"service_account",...}'
export GOOGLE_SHEET_ID='...'
export GOOGLE_DRIVE_FOLDER_ID='...'
python src/job_agent.py run --max-jobs 5
```

## CLI tools

```bash
python src/job_agent.py fetch
python src/job_agent.py deduplicate --jobs-json '[{"url":"https://example.com/job"}]' --existing-url https://example.com/old
python src/job_agent.py tailor --job-json '{"company":"Example","role":"Python Developer","url":"https://example.com/job"}'
python src/job_agent.py append --jobs-json '[{"company":"Example","role":"Python Developer","location":"Remote","url":"https://example.com/job"}]'
python src/job_agent.py run --dry-run --max-jobs 5
```

## Security

`.env`, private keys, credential JSON, and common secret files are excluded by `.gitignore`. Never paste credentials into config or source files. GitHub Actions writes secrets only to `$HERMES_HOME/.env` at runtime.

## Sheet format

The Sheet header is created automatically:

`Date | Company | Role | Location | Match Score | Job URL | Tailored Resume | Status`
