"""
config.py
All configuration, constants, and settings for EVA.
Edit this file to customize EVA for your setup.
"""

# ─────────────────────────────────────────────
# CREDENTIALS
# ─────────────────────────────────────────────
GEMINI_API_KEY    = "YOUR_GEMINI_API_KEY"
SUMMARY_RECIPIENT = "you@gmail.com"       # Email address to receive the daily summary
CREDENTIALS_FILE  = "credentials.json"    # OAuth2 credentials downloaded from Google Cloud
TOKEN_FILE        = "token.json"          # Auto-generated on first run — do not edit

# ─────────────────────────────────────────────
# GMAIL SETTINGS
# ─────────────────────────────────────────────
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]

MAX_EMAILS        = 2000   # Safety cap on how many inbox emails to scan. Set to None for no limit.
BATCH_SIZE        = 15     # Number of emails sent to Gemini per API call (keep between 10-20)
BODY_CHAR_LIMIT   = 1500   # Max characters extracted from each email body (keeps token costs low)

# ─────────────────────────────────────────────
# LEGAL CASE TYPES
# Add or remove types to match your practice areas.
# ─────────────────────────────────────────────
LEGAL_CASE_TYPES = [
    "Personal Injury",
    "Car Accident",
    "Workers Compensation",
    "Criminal Defense",
    "DUI / DWI",
    "Family Law",
    "Divorce",
    "Child Custody",
    "Immigration",
    "Estate Planning",
    "Probate",
    "Real Estate",
    "Employment Law",
    "Bankruptcy",
    "Civil Litigation",
    "Medical Malpractice",
    "Social Security Disability",
    "Business Law",
    "Other",
    "Unknown",
]
