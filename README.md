# email-cleaner

A small Python script that moves old email to Trash. It works with providers that
allow IMAP password login. No extra packages.

## Setup
1. Find your provider's IMAP server name and turn on IMAP access if needed.
2. If your provider offers app passwords, create one for this script.
3. Never save a password in this repo.

## Usage
```bash
python3 clean.py imap.example.com you@example.com             # dry run: only counts
python3 clean.py imap.example.com you@example.com --apply     # move matches to Trash
python3 clean.py imap.example.com you@example.com --from news@example.com --days 365
```

By default it checks `INBOX` for mail older than 180 days. Flagged or starred
messages are skipped. How long Trash is kept depends on your provider.
