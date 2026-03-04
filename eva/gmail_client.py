"""
gmail_client.py
Handles all Gmail API authentication, email fetching, and email sending.
"""

import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

import google.auth
from google.auth import impersonated_credentials
from googleapiclient.discovery import build

from eva.config import (
    SERVICE_ACCOUNT_EMAIL,
    SCOPES,
    GMAIL_ACCOUNT,
    MAX_EMAILS,
    BODY_CHAR_LIMIT,
    SUMMARY_RECIPIENT,
)


def authenticate() -> object:
    """
    Authenticate with Gmail via ADC + service account impersonation.
    On Cloud Run the attached service account is used automatically.
    Locally, run: gcloud auth application-default login

    Returns:
        Gmail API service object
    """
    source_creds, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    creds = impersonated_credentials.Credentials(
        source_credentials=source_creds,
        target_principal=SERVICE_ACCOUNT_EMAIL,
        target_scopes=SCOPES,
        subject=GMAIL_ACCOUNT,
    )
    return build("gmail", "v1", credentials=creds)


def _extract_body(payload: dict) -> str:
    """
    Recursively extract plain text body from a Gmail message payload.

    Args:
        payload: Gmail message payload dict

    Returns:
        Decoded plain text string, truncated to BODY_CHAR_LIMIT
    """
    body = ""
    if "parts" in payload:
        for part in payload["parts"]:
            if part["mimeType"] == "text/plain":
                data = part["body"].get("data", "")
                if data:
                    body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                    break
            elif "parts" in part:
                body = _extract_body(part)
                if body:
                    break
    elif payload.get("mimeType") == "text/plain":
        data = payload["body"].get("data", "")
        if data:
            body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    return body[:BODY_CHAR_LIMIT]


def fetch_inbox_ids(service) -> list[dict]:
    """
    Fetch all message IDs from the inbox, up to MAX_EMAILS.

    Args:
        service: Authenticated Gmail API service

    Returns:
        List of message ID dicts [{"id": "...", "threadId": "..."}, ...]
    """
    print("Fetching emails from inbox...")
    messages = []
    page_token = None

    while True:
        kwargs = {"userId": "me", "labelIds": ["INBOX"], "maxResults": 500, "q": "newer_than:1d"}
        if page_token:
            kwargs["pageToken"] = page_token

        result = service.users().messages().list(**kwargs).execute()
        batch = result.get("messages", [])
        messages.extend(batch)
        print(f"  Fetched {len(messages)} emails so far...")

        if MAX_EMAILS and len(messages) >= MAX_EMAILS:
            messages = messages[:MAX_EMAILS]
            break

        page_token = result.get("nextPageToken")
        if not page_token:
            break

    print(f"Total emails to process: {len(messages)}")
    return messages


def fetch_email_details(service, msg_ids: list[dict]) -> list[dict]:
    """
    Fetch full content for a batch of message IDs.

    Args:
        service:  Authenticated Gmail API service
        msg_ids:  List of message ID dicts from fetch_inbox_ids()

    Returns:
        List of email dicts with keys: from, subject, date, body
    """
    emails = []
    for msg in msg_ids:
        try:
            full = service.users().messages().get(
                userId="me", id=msg["id"], format="full"
            ).execute()
            headers = {h["name"]: h["value"] for h in full["payload"]["headers"]}
            emails.append({
                "from":    headers.get("From", ""),
                "subject": headers.get("Subject", ""),
                "date":    headers.get("Date", ""),
                "body":    _extract_body(full["payload"]),
            })
        except Exception as e:
            print(f"  Skipped message {msg['id']}: {e}")

    return emails


def send_summary(service, html_content: str, csv_strict: str, csv_broad: str, lead_count: int) -> None:
    """
    Send the daily lead summary email with two CSV attachments.

    Args:
        service:      Authenticated Gmail API service
        html_content: HTML body of the summary email
        csv_strict:   CSV with leads that have first name, last name, and email
        csv_broad:    CSV with leads that have first name, last name, and email or phone
        lead_count:   Number of leads found (used in subject line)
    """
    today   = datetime.now().strftime("%B %d, %Y")
    date_str = datetime.now().strftime('%Y-%m-%d')
    subject = f"EVA Lead Summary - {lead_count} Leads - {today}"

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"]    = "me"
    msg["To"]      = SUMMARY_RECIPIENT

    msg.attach(MIMEText(html_content, "html"))

    for csv_content, label in [(csv_strict, "MyCase"), (csv_broad, "GoogleForms")]:
        attachment = MIMEBase("text", "csv")
        attachment.set_payload(csv_content.encode("utf-8"))
        encoders.encode_base64(attachment)
        filename = f"leads_{label}_{date_str}.csv"
        attachment.add_header("Content-Disposition", "attachment", filename=filename)
        msg.attach(attachment)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()
    print(f"Summary email sent to {SUMMARY_RECIPIENT}")
