"""
main.py
Entry point for EVA. Run this file directly or via Task Scheduler.

Usage:
    python main.py
"""

import time
from datetime import datetime

from eva import gmail_client, extractor, leads, reporter, sheets_client
from eva.config import BATCH_SIZE, GMAIL_ACCOUNT, SUMMARY_RECIPIENT


def main() -> None:
    print("=" * 50)
    print("  EVA - Legal Lead Extractor")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Scanning:  {GMAIL_ACCOUNT}")
    print(f"  Report to: {SUMMARY_RECIPIENT}")
    print("=" * 50)

    # ── Authenticate ──────────────────────────────
    service = gmail_client.authenticate()
    client  = extractor.init_model()

    # ── Fetch all inbox email IDs ─────────────────
    message_ids = gmail_client.fetch_inbox_ids(service)
    total       = len(message_ids)

    # ── Extract leads in batches ──────────────────
    all_leads = []
    for i in range(0, total, BATCH_SIZE):
        batch_ids = message_ids[i : i + BATCH_SIZE]
        end       = min(i + BATCH_SIZE, total)
        print(f"  Processing emails {i + 1}–{end} of {total}...")

        emails     = gmail_client.fetch_email_details(service, batch_ids)
        batch_leads = extractor.extract_leads(client, emails)
        all_leads.extend(batch_leads)
        time.sleep(1)  # Rate limiting

    print(f"\nRaw leads extracted:              {len(all_leads)}")

    # ── Deduplicate ───────────────────────────────
    unique_leads = leads.deduplicate(all_leads)
    print(f"Unique leads after deduplication: {len(unique_leads)}")

    if not unique_leads:
        print("No leads found. No email sent.")
        return

    # ── Push to Google Sheets ──────────────────────
    sheets_client.append_leads(unique_leads)

    # ── Build and send summary ────────────────────
    html = reporter.build_html(unique_leads, total)
    csv_strict, csv_broad = reporter.build_csvs(unique_leads)
    gmail_client.send_summary(service, html, csv_strict, csv_broad, len(unique_leads))

    print("\nDone!")


if __name__ == "__main__":
    main()
