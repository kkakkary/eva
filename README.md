# EVA — Legal Lead Extractor

EVA scans your Gmail inbox, uses Gemini AI to identify and extract legal leads, and emails you a daily summary with a CSV attachment every morning at 8 AM.

**Output format:** `First Name, Last Name, Email, Phone, Case Type`

---

## Project Structure

```
eva/
├── eva/
│   ├── __init__.py
│   ├── config.py          # All settings and constants
│   ├── gmail_client.py    # Gmail API auth, fetching, sending
│   ├── extractor.py       # Gemini AI lead extraction
│   ├── leads.py           # Deduplication logic
│   └── reporter.py        # CSV and HTML email builder
├── main.py                # Entry point
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup

### 1. Install prerequisites

- [Python 3.11+](https://www.python.org/downloads/)
- [Google Cloud CLI](https://cloud.google.com/sdk/docs/install)

### 2. Clone and install dependencies

```bash
git clone https://github.com/kkakkary/eva.git
cd eva
python -m venv .venv

# Mac/Linux
.venv/bin/pip install -r requirements.txt

# Windows
.venv\Scripts\pip install -r requirements.txt
```

### 3. Get a Gemini API key

1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Click **Create API key** and select your GCP project
3. Copy the key

### 4. Set up Gmail access (Google Cloud)

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create or select a project
2. Enable the **Gmail API**
3. Go to **IAM & Admin → Service Accounts** → create a service account
4. Grant it `roles/iam.serviceAccountTokenCreator` on itself
5. Enable **Domain-wide Delegation** on the service account
6. In [Google Workspace Admin](https://admin.google.com) → Security → API Controls → Domain-wide Delegation → **Add new**:
   - Client ID: *(your service account's OAuth2 Client ID)*
   - Scopes: `https://www.googleapis.com/auth/gmail.readonly,https://www.googleapis.com/auth/gmail.send`

### 5. Configure EVA

Copy `.env.example` to `.env` and fill in your values:

```
GEMINI_API_KEY=your_gemini_api_key_here
GMAIL_ACCOUNT=inbox@yourdomain.com
SUMMARY_RECIPIENT=you@yourdomain.com
SERVICE_ACCOUNT_EMAIL=your-sa@your-project.iam.gserviceaccount.com
```

Customize `LEGAL_CASE_TYPES` in `eva/config.py` to match your practice areas.

### 6. Authenticate and run

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project YOUR_PROJECT_ID

# Mac/Linux
.venv/bin/python main.py

# Windows
.venv\Scripts\python main.py
```

---

## Scheduling

### Windows Task Scheduler

1. Open **Task Scheduler** → **Create Basic Task**
2. **Trigger:** Daily at 8:00 AM
3. **Action:** Start a program
   - Program: `C:\path\to\eva\.venv\Scripts\python.exe`
   - Arguments: `C:\path\to\eva\main.py`
   - Start in: `C:\path\to\eva\`
4. Check **Run whether user is logged on or not**

### Mac/Linux (cron)

```bash
crontab -e
```

Add:
```
0 8 * * * /path/to/eva/.venv/bin/python /path/to/eva/main.py >> /path/to/eva/eva.log 2>&1
```

---

## Configuration Reference

| Setting | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | — | Your Gemini API key |
| `GMAIL_ACCOUNT` | — | Gmail inbox to scan |
| `SUMMARY_RECIPIENT` | — | Email address to receive daily summary |
| `SERVICE_ACCOUNT_EMAIL` | — | GCP service account with domain-wide delegation |
| `MAX_EMAILS` | `2000` | Max inbox emails to scan per run |
| `BATCH_SIZE` | `15` | Emails per Gemini API call |
| `BODY_CHAR_LIMIT` | `1500` | Max characters read per email body |

---

## Notes

- EVA only scans emails from the **last 24 hours** on each run.
- **Deduplication:** If the same person emailed multiple times, they appear once in the summary with a touchpoint count.
- **`.env` is in `.gitignore`** — never commit it.
