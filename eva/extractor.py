"""
extractor.py
Handles sending email batches to Gemini and parsing structured lead data.
"""

import json
import re

import google.generativeai as genai

from eva.config import GEMINI_API_KEY, LEGAL_CASE_TYPES


def init_model() -> genai.GenerativeModel:
    """
    Initialize and return the Gemini model.

    Returns:
        Configured Gemini GenerativeModel instance
    """
    genai.configure(api_key=GEMINI_API_KEY)
    return genai.GenerativeModel("gemini-1.5-flash")


def extract_leads(model: genai.GenerativeModel, email_batch: list[dict]) -> list[dict]:
    """
    Send a batch of emails to Gemini and extract legal lead data.

    Each lead is returned as a dict with keys:
        first_name, last_name, email, phone, case_type

    Args:
        model:       Initialized Gemini model
        email_batch: List of email dicts (from, subject, date, body)

    Returns:
        List of lead dicts extracted from the batch
    """
    emails_text = ""
    for i, email in enumerate(email_batch, 1):
        emails_text += (
            f"\n--- EMAIL {i} ---\n"
            f"From: {email['from']}\n"
            f"Subject: {email['subject']}\n"
            f"Date: {email['date']}\n"
            f"Body: {email['body']}\n"
        )

    case_types_str = ", ".join(LEGAL_CASE_TYPES)

    prompt = f"""
You are a legal intake assistant. Analyze these emails and extract potential legal leads.
A lead is anyone inquiring about legal services, seeking a consultation, or describing a legal situation.
Ignore newsletters, automated notifications, receipts, spam, and internal business emails.

For each lead found, return a JSON array with objects containing:
- first_name: first name only (string or null)
- last_name:  last name only (string or null)
- email:      email address (string or null)
- phone:      phone number formatted as (XXX) XXX-XXXX if possible (string or null)
- case_type:  pick the single best match from this list ONLY: {case_types_str}

If no leads are found, return an empty array [].
Return ONLY valid JSON. No explanation, no markdown, no code fences.

EMAILS TO ANALYZE:
{emails_text}
"""

    try:
        response = model.generate_content(prompt)
        text = re.sub(r"```json|```", "", response.text.strip()).strip()
        leads = json.loads(text)
        return leads if isinstance(leads, list) else []
    except Exception as e:
        print(f"  Gemini extraction error: {e}")
        return []
