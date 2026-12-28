#!/usr/bin/env python3
"""Move old email to Trash on any IMAP server. Dry run by default."""
import argparse
import datetime
import getpass
import imaplib
import re

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def check(result):
    status, data = result
    if status != "OK":
        raise SystemExit(f"IMAP error: {data}")
    return data


def find_trash(imap):
    # Servers flag their trash folder with \Trash, whatever it is called.
    for line in check(imap.list()):
        match = re.match(rb'\((?P<flags>[^)]*)\) (?:"[^"]*"|NIL) (?P<name>.+)', line or b"")
        if match and rb"\trash" in match["flags"].lower():
            return match["name"].decode().strip('"')
    raise SystemExit("Trash folder not found. Pass its name with --trash.")


def criteria(args, today):
    day = today - datetime.timedelta(days=args.days)
    parts = ["UNFLAGGED", "BEFORE", f"{day.day}-{MONTHS[day.month - 1]}-{day.year}"]
    if args.sender:
        parts += ["FROM", quote(args.sender)]
    if args.subject:
        parts += ["SUBJECT", quote(args.subject)]
    return parts


def move(imap, ids, trash):
    for i in range(0, len(ids), 500):
        batch = b",".join(ids[i:i + 500]).decode()
        if "MOVE" in imap.capabilities:
            check(imap.uid("MOVE", batch, quote(trash)))
        else:
            check(imap.uid("COPY", batch, quote(trash)))
            check(imap.uid("STORE", batch, "+FLAGS", r"(\Deleted)"))
            check(imap.uid("EXPUNGE", batch))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", help="IMAP server, for example imap.example.com")
    parser.add_argument("user", help="your email address or username")
    parser.add_argument("--folder", default="INBOX", help="folder to clean (default: %(default)s)")
    parser.add_argument("--days", type=int, default=180,
                        help="only mail older than this many days (default: %(default)s)")
    parser.add_argument("--from", dest="sender", help="only mail from this sender")
    parser.add_argument("--subject", help="only mail with this text in the subject")
    parser.add_argument("--trash", help="trash folder name, if not found automatically")
    parser.add_argument("--apply", action="store_true", help="actually move matches to Trash")
    args = parser.parse_args(argv)
    if args.days < 1:
        parser.error("--days must be at least 1")

    with imaplib.IMAP4_SSL(args.server) as imap:
        imap.login(args.user, getpass.getpass("Password or app password: "))
        # Refresh capabilities: many servers list more after login.
        imap.capabilities = tuple(check(imap.capability())[0].decode().upper().split())
        trash = args.trash or find_trash(imap)
        if args.folder.lower() == trash.lower():
            raise SystemExit("The folder to clean can't be the trash folder.")
        if args.apply and not {"MOVE", "UIDPLUS"} & set(imap.capabilities):
            raise SystemExit("This server can't move messages safely. Nothing changed.")
        check(imap.select(quote(args.folder), readonly=not args.apply))
        ids = check(imap.uid("SEARCH", *criteria(args, datetime.date.today())))[0].split()
        print(f"{len(ids)} messages match in {args.folder}.")

        if not args.apply:
            print("Dry run: nothing changed. Add --apply to move them to Trash.")
            return
        if not ids or input("Type 'yes' to move them to Trash: ") != "yes":
            print("Nothing changed.")
            return
        move(imap, ids, trash)
        print(f"Moved {len(ids)} messages to {trash}.")


if __name__ == "__main__":
    main()
