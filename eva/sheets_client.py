"""
sheets_client.py
Appends deduplicated leads to a Google Sheet, skipping rows that already exist.
Only appends — never modifies or deletes existing data.
"""

from datetime import datetime

import google.auth
from google.auth import impersonated_credentials
from googleapiclient.discovery import build

from eva.config import SERVICE_ACCOUNT_EMAIL, SCOPES

# Columns: Person | Date | Lead Name | Email | Phone | Lead Source | Action | Notes
# We only fill: Person="AI", Date=today, Lead Name="Last, First", Email, Phone


import re

SHEET_TAB_NAME = "Month"


def _normalize_phone(phone: str) -> str:
    """Strip a phone number to digits only for consistent comparison."""
    return re.sub(r"\D", "", phone.strip())


def _normalize_name(name: str) -> str:
    """Normalize a name for comparison: lowercase, collapse whitespace, strip spaces around commas."""
    name = name.strip().lower()
    name = re.sub(r"\s*,\s*", ",", name)
    name = re.sub(r"\s+", " ", name)
    return name


def _get_credentials():
    """Build impersonated credentials for Sheets and Drive access."""
    source_creds, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    return impersonated_credentials.Credentials(
        source_credentials=source_creds,
        target_principal=SERVICE_ACCOUNT_EMAIL,
        target_scopes=SCOPES,
    )


def _find_spreadsheet_id() -> str:
    """Search Google Drive for a spreadsheet named '{Month} {Year} Leads'."""
    name = datetime.now().strftime("%B %Y Leads")
    creds = _get_credentials()
    drive = build("drive", "v3", credentials=creds)
    results = drive.files().list(
        q=f"name='{name}' and mimeType='application/vnd.google-apps.spreadsheet' and trashed=false",
        fields="files(id, name)",
        pageSize=1,
    ).execute()
    files = results.get("files", [])
    if not files:
        raise FileNotFoundError(f"No spreadsheet found named '{name}'. Create it in Google Drive first.")
    print(f"Found spreadsheet: '{files[0]['name']}' ({files[0]['id']})")
    return files[0]["id"]


def _fetch_existing_keys(service, spreadsheet_id: str, sheet_name: str) -> set[str]:
    """
    Read existing rows and return a set of dedup keys (emails and phone numbers).
    A lead is a duplicate if its email OR phone already exists.
    Column layout: A=Person, B=Date, C=Lead Name, D=Email, E=Phone
    """
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{sheet_name}'!C:E",
    ).execute()
    rows = result.get("values", [])

    keys = set()
    for row in rows[1:]:  # skip header
        if not row:
            continue
        email = (row[1] if len(row) > 1 else "").strip().lower()
        phone = _normalize_phone(row[2] if len(row) > 2 else "")
        if email:
            keys.add(f"email:{email}")
        if phone:
            keys.add(f"phone:{phone}")

    return keys


def _lead_keys(lead: dict) -> list[str]:
    """Return dedup keys for a lead — one for email, one for phone."""
    keys = []
    email = (lead.get("email") or "").strip().lower()
    phone = _normalize_phone(lead.get("phone") or "")
    if email:
        keys.append(f"email:{email}")
    if phone:
        keys.append(f"phone:{phone}")
    return keys


def append_leads(leads: list[dict], sheet_name: str | None = None) -> int:
    """
    Append broad leads to the Google Sheet, skipping duplicates.
    Only appends new rows — never modifies existing data.

    Args:
        leads:      Deduplicated list of lead dicts
        sheet_name: Name of the sheet tab

    Returns:
        Number of new leads appended
    """
    broad = [
        l for l in leads
        if l.get("first_name") and (l.get("email") or l.get("phone"))
    ]

    if sheet_name is None:
        sheet_name = SHEET_TAB_NAME
    spreadsheet_id = _find_spreadsheet_id()
    creds = _get_credentials()
    service = build("sheets", "v4", credentials=creds)
    existing_keys = _fetch_existing_keys(service, spreadsheet_id, sheet_name)
    today = datetime.now().strftime("%m/%d/%Y")

    new_rows = []
    for lead in broad:
        lead_keys = _lead_keys(lead)
        if any(k in existing_keys for k in lead_keys):
            continue
        existing_keys.update(lead_keys)

        last = (lead.get("last_name") or "").strip()
        first = (lead.get("first_name") or "").strip()
        lead_name = f"{last}, {first}" if last else first

        new_rows.append([
            "AI",                              # Person(AI)
            today,                             # Date
            lead_name,                         # Lead Name (Last, First)
            lead.get("email") or "",           # Email
            lead.get("phone") or "",           # Phone
            "",                                # Lead Source
            "",                                # Action
            "",                                # Notes
        ])

    if new_rows:
        service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!A:H",
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body={"values": new_rows},
        ).execute()

    print(f"Google Sheets: {len(new_rows)} new leads appended, {len(broad) - len(new_rows)} duplicates skipped.")
    return len(new_rows)
