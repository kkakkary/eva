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
├── .gitignore
└── README.md
```

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Get a Gemini API key
Go to [Google AI Studio](https://aistudio.google.com/) and create an API key.

### 3. Enable the Gmail API
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the **Gmail API**
4. Go to **Credentials** → Create **OAuth 2.0 Client ID** (Desktop App)
5. Download the credentials as `credentials.json` and place it in the project root

### 4. Configure EVA
Edit `eva/config.py`:
```python
GEMINI_API_KEY    = "your-gemini-api-key"
SUMMARY_RECIPIENT = "you@gmail.com"
```

Customize `LEGAL_CASE_TYPES` to match your practice areas.

### 5. First run
```bash
python main.py
```
A browser window will open for Gmail authorization. After approving, `token.json` is saved and future runs are fully automated.

---

## Scheduling (Windows Task Scheduler)

1. Open **Task Scheduler** → **Create Basic Task**
2. **Trigger:** Daily at 8:00 AM
3. **Action:** Start a program
   - Program: `python`
   - Arguments: `C:\path\to\eva\main.py`
   - Start in: `C:\path\to\eva\`
4. Check **Run whether user is logged on or not**

---

## Configuration Reference

| Setting | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | — | Your Gemini API key |
| `SUMMARY_RECIPIENT` | — | Email address to receive daily summary |
| `MAX_EMAILS` | `2000` | Max inbox emails to scan. `None` = no limit |
| `BATCH_SIZE` | `15` | Emails per Gemini API call |
| `BODY_CHAR_LIMIT` | `1500` | Max characters read per email body |

---

## Notes

- **First run on a large inbox will take time.** A 2,000 email inbox takes roughly 5–10 minutes depending on Gemini response times.
- **`credentials.json` and `token.json` are in `.gitignore`** — never commit these files.
- **Deduplication:** If the same person emailed multiple times, they appear once in the summary with a touchpoint count.
