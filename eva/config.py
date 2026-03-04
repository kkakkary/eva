"""
config.py
All configuration, constants, and settings for EVA.
Secrets are loaded from a .env file — never hardcode credentials here.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# CREDENTIALS  (set these in .env, not here)
# ─────────────────────────────────────────────
GEMINI_API_KEY    = os.environ["GEMINI_API_KEY"]
GMAIL_ACCOUNT     = os.environ["GMAIL_ACCOUNT"]
SUMMARY_RECIPIENT = os.environ["SUMMARY_RECIPIENT"]
SERVICE_ACCOUNT_EMAIL = os.environ["SERVICE_ACCOUNT_EMAIL"]

# ─────────────────────────────────────────────
# GMAIL SETTINGS
# ─────────────────────────────────────────────
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly",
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
