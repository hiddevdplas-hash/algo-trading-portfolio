# Locked-period opens (2025-01-01 →), one row per open, never edited after it is written

| date (Amsterdam) | idea | card version + commit | engine hash | symbols | sceptic report | user go | ledger test id | result |
|---|---|---|---|---|---|---|---|---|

## Baskets (process 2): written only by `gatekeeper/open_locked.py`, one line per step, never edited

Kinds of line: `opening` (with the one-time token; committed before anything after 2024 is built or read), `result` ("not failed" or
"failed", no figure), `aborted` (a failure after the opening line; no figure), `crash note` (before the one re-start).
**An aborted open counts as the crash of DESIGN A25 item 9:** one re-start, with a note, and only if no row and no sealed member
file exist; a second one goes to the user and the sceptic. If the row exists and only the result line is missing, the script's
`--finish` writes it. The last non-empty line of this file must be the opening line while an open runs, so nothing else is
appended here by hand.

| time (Amsterdam) | basket | kind | text |
|---|---|---|---|
