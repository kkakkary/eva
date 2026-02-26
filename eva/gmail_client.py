"""
gmail_client.py
Handles all Gmail API authentication, email fetching, and email sending.
"""

import os
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from eva.config import (
    CREDENTIALS_FILE,
    TOKEN_FILE,
    SCOPES,
    MAX_EMAILS,
    BODY_CHAR_LIMIT,
    SUMMARY_RECIPIENT,
)


def authenticate() -> object:
    """
    Authenticate with Gmail via OAuth2.
    Opens a browser on first run to authorize access, then saves token.json
    for all future runs without prompting.

    Returns:
        Gmail API service object
    """
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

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
        kwargs = {"userId": "me", "labelIds": ["INBOX"], "maxResults": 500}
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


def send_summary(service, html_content: str, csv_content: str, lead_count: int) -> None:
    """
    Send the daily lead summary email with a CSV attachment.

    Args:
        service:      Authenticated Gmail API service
        html_content: HTML body of the summary email
        csv_content:  CSV string to attach
        lead_count:   Number of leads found (used in subject line)
    """
    today   = datetime.now().strftime("%B %d, %Y")
    subject = f"EVA Lead Summary - {lead_count} Leads - {today}"

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"]    = "me"
    msg["To"]      = SUMMARY_RECIPIENT

    msg.attach(MIMEText(html_content, "html"))

    attachment = MIMEBase("text", "csv")
    attachment.set_payload(csv_content.encode("utf-8"))
    encoders.encode_base64(attachment)
    filename = f"leads_{datetime.now().strftime('%Y-%m-%d')}.csv"
    attachment.add_header("Content-Disposition", "attachment", filename=filename)
    msg.attach(attachment)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()
    print(f"Summary email sent to {SUMMARY_RECIPIENT}")
